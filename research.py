"""Local research jobs. Persist measured games and reconstruct observations on export."""
import csv
import io
import json
import os
import re
import threading
from concurrent.futures import ThreadPoolExecutor, as_completed
from importlib import import_module
from pathlib import Path
from random import Random
from types import SimpleNamespace
from uuid import uuid4

from agents import Agent, NAMES, PROVIDERS
from bench import game, summary
from engine import LAYOUTS, generate

ROOT = Path(__file__).resolve().parent / 'runs' / 'research'
LOCK = threading.Lock()
ACTIVE = None
CUSTOM = os.getenv('TILEBENCH_MODEL')


def options():
    return dict(custom=bool(CUSTOM),providers=[p for p in PROVIDERS[1:]
                if os.getenv(p.upper()+'_API_KEY')], layouts=list(LAYOUTS))


def validate(data):
    fields = dict(seed=(0,10**9), count=(1,10000), trials=(1,100), dfs=(1,100000),
                  mcts=(1,1000), calls=(0,10000))
    for k,(lo,hi) in fields.items():
        if type(data[k]) != int or not lo <= data[k] <= hi:
            raise ValueError(k)
    if type(data['live'])!=bool:
        raise ValueError('live')
    names = data['agents']
    if not isinstance(names,list) or not names or len(set(names))!=len(names):
        raise ValueError('agents')
    if set(names)-set(NAMES)-({'custom'} if CUSTOM else set()):
        raise ValueError('model unavailable')
    if data['layout'] not in LAYOUTS or data['mode'] not in ('solvable','random') or data['split'] not in ('heldout','tune'):
        raise ValueError('condition')
    external = set(names)&set(PROVIDERS[1:])
    if external:
        if (len(external)!=1 or not external.issubset(options()['providers']) or
                not data['calls'] or data.get('confirm') is not True or
                not re.fullmatch(r'[a-zA-Z0-9][a-zA-Z0-9_./:-]{0,120}',data['model'])):
            raise ValueError('provider, model, approval or call cap')
    total = data['count']*data['trials']*len(names)
    if total>50000 or (data['live'] and total!=len(names)):
        raise ValueError('game count')
    return total


def profile(board,seed):
    # Independent random policies, never the construction witness.
    cleared = []
    for probe in range(5):
        rng = Random(f'probe-v1:{seed}:{probe}')
        b = board
        while moves := b.moves():
            b = b.remove(rng.choice(moves))
        cleared.append(1-b.live.bit_count()/144)
    score = sum(cleared)/len(cleared)
    return dict(seed=seed,opening_pairs=len(board.moves()),probe_clearance=score,
                difficulty='Hard' if score<.5 else 'Moderate' if score<.85 else 'Easy')


class CustomAgent(Agent):
    def __init__(self,seed):
        super().__init__('custom',seed,72)
        module = import_module(CUSTOM)
        self.model = str(module.VERSION)
        if not re.fullmatch(r'[a-zA-Z0-9][a-zA-Z0-9_./:-]{0,120}',self.model):
            raise ValueError('Invalid custom model version')
        self.policy = module.create(seed)

    def choose(self,board):
        action = self.policy(board)
        if not isinstance(action,(tuple,list)) or len(action)!=2:
            raise ValueError('Invalid custom model decision')
        return tuple(action)


class Interrupted(Exception):
    pass


class Job:
    def __init__(self,data):
        self.total = validate(data)
        self.config = data
        self.id = uuid4().hex
        self.folder = ROOT/self.id
        self.folder.mkdir(parents=True)
        self.rows = []
        self.boards = []
        self.live = {}
        self.state = 'running'
        self.stop = threading.Event()
        self.calls = data['calls']
        self.issue = None
        self.write('config',data)

    def write(self,key,obj):
        file = self.folder/(key+'.json')
        tmp = file.with_suffix('.tmp')
        tmp.write_text(json.dumps(obj),encoding='utf8')
        tmp.replace(file)

    def play(self,name,b,seed,t,info):
        d = self.config
        args = SimpleNamespace(layout=d['layout'],mode=d['mode'],split=d['split'],
             budget=d.get(name,72) if name in ('dfs','mcts') else 72,
             cap=d['calls'],calls=self.calls,model=d.get('model'))
        def observe(history):
            if self.stop.is_set():
                raise Interrupted
            if d['live']:
                self.live[name] = dict(history=history.copy(),outcome='playing')
                if self.stop.wait(.32):
                    raise Interrupted
        custom = CustomAgent(seed*1000003+t) if name=='custom' else None
        row = game(b,name,seed,t,args,self.id,observe,custom)
        if name in PROVIDERS[1:]:
            self.calls = args.calls
        row.update(difficulty=info['difficulty'],opening_pairs=info['opening_pairs'],
                   probe_clearance=info['probe_clearance'],live=d['live'])
        if d['live']:
            self.live[name] = dict(history=json.loads(row['history']),outcome=row['outcome'])
        return row

    def record(self,row):
        with (self.folder/'games.jsonl').open('a',encoding='utf8') as f:
            f.write(json.dumps(row)+'\n')
        self.rows.append(row)

    def run(self):
        d = self.config
        try:
            for index in range(d['seed'],d['seed']+d['count']):
                if self.stop.is_set():
                    raise Interrupted
                seed = index if d['split']=='heldout' else -1-index
                b = generate(d['layout'],seed,d['mode'])
                info = profile(b,seed)
                self.boards.append(info)
                if d['live']:
                    self.geometry = dict(slots=b.slots,faces=b.faces)
                    with ThreadPoolExecutor(max_workers=len(d['agents'])) as pool:
                        jobs = [pool.submit(self.play,n,b,seed,0,info) for n in d['agents']]
                        for task in as_completed(jobs):
                            self.record(task.result())
                else:
                    for t in range(d['trials']):
                        for name in d['agents']:
                            if self.stop.is_set():
                                raise Interrupted
                            self.record(self.play(name,b,seed,t,info))
            self.state = 'finished'
        except Interrupted:
            self.state = 'stopped'
        except Exception as exc:
            self.issue = type(exc).__name__
            self.state = 'failed'
        finally:
            self.write('result',dict(state=self.state,issue=self.issue,boards=self.boards))

    def snapshot(self):
        return dict(id=self.id,total=self.total,state=self.state,issue=self.issue,
                    completed=len(self.rows),config=self.config,live=self.live.copy(),
                    geometry=getattr(self,'geometry',None),calls_left=self.calls)


def folder_for(uid):
    if not re.fullmatch('[a-f0-9]{32}',uid):
        raise ValueError('id')
    return ROOT/uid


def load(path):
    return json.loads(path.read_text(encoding='utf8'))


def get_rows(uid):
    job = ACTIVE
    if job and job.id==uid:
        return job.rows.copy()
    file = folder_for(uid)/'games.jsonl'
    if not file.exists():
        return []
    with file.open(encoding='utf8') as f:
        return [json.loads(line) for line in f if line.endswith('\n')]


def api(action,data):
    global ACTIVE
    if action=='list':
        files = sorted(ROOT.glob('*/config.json'),key=lambda f:f.stat().st_mtime,reverse=True)
        runs = [dict(id=f.parent.name,config=load(f),has_games=(f.parent/'games.jsonl').exists())
                for f in files]
        running = ACTIVE.id if ACTIVE and ACTIVE.state=='running' else None
        return dict(options=options(),runs=runs,running=running)
    if action=='start':
        with LOCK:
            if ACTIVE and ACTIVE.state=='running':
                raise ValueError('A job is already running')
            ACTIVE = Job(data)
            threading.Thread(target=ACTIVE.run,daemon=True).start()
            return ACTIVE.snapshot()
    uid = data['id']
    path = folder_for(uid)
    job = ACTIVE
    if action=='stop' and job and uid==job.id:
        job.stop.set()
        return job.snapshot()
    if action=='status':
        if job and uid==job.id:
            return job.snapshot()
        result = load(path/'result.json') if (path/'result.json').exists() else dict(state='interrupted')
        config = load(path/'config.json')
        return dict(id=uid,config=config,state=result['state'],issue=result.get('issue'),
                    completed=len(get_rows(uid)),total=validate_saved(config))
    if action=='stats':
        rows = get_rows(uid)
        report = summary(rows)
        boards = {r['board_seed']:dict(seed=r['board_seed'],difficulty=r['difficulty'],
                   opening_pairs=r['opening_pairs'],probe_clearance=r['probe_clearance']) for r in rows}
        report.update(boards=list(boards.values()),decisions=sum(r['decisions'] for r in rows))
        return report
    raise ValueError('action')


def validate_saved(d):
    return d['count']*d['trials']*len(d['agents'])


def observations(rows):
    board = None
    last = None
    for r in rows:
        key = (r['layout'],r['board_seed'],r['generation_mode'],r['generator_version'])
        if key!=last:
            board = generate(*key)
            last = key
        b = board
        moves = json.loads(r['history'])
        for step,ms in enumerate(json.loads(r['latencies_ms'])):
            pair = moves[step] if step<len(moves) else None
            yield dict(experiment_id=r['experiment_id'],game_id=r['game_id'],agent=r['agent'],
                model_version=r['model_version'],board_seed=r['board_seed'],trial=r['trial'],
                split=r['split'],difficulty=r['difficulty'],step=step,latency_ms=ms,
                tiles=[[i,b.faces[i],*slot] for i,slot in enumerate(b.slots) if b.live>>i&1],
                legal=b.moves(),action=pair,outcome=r['outcome'],final_clearance=r['tiles_cleared']/144)
            if pair is not None:
                b = b.remove(pair)


def export(uid,kind):
    rows = get_rows(uid)
    if kind=='decisions.jsonl':
        for item in observations(rows):
            yield json.dumps(item,separators=(',',':'))+'\n'
    elif kind=='games.csv' and rows:
        buf = io.StringIO()
        writer = csv.DictWriter(buf,fieldnames=list(rows[0]))
        writer.writeheader()
        for r in rows:
            writer.writerow(r)
            yield buf.getvalue()
            buf.seek(0)
            buf.truncate()
    elif kind=='summary.json':
        yield json.dumps(api('stats',dict(id=uid)),indent=2)
    else:
        for item in rows:
            yield json.dumps(item)+'\n'

