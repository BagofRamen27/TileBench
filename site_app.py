from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import json
from random import Random
from dataclasses import replace
from engine import group
import webbrowser
import research
from engine import generate
from agents import Agent, Unsolvable


def reshuffle(board, seed):
    """Interactive play only. Preserve live inventory and expose a pair."""
    free = board.opened()
    if len(free) < 2:
        raise ValueError
    rng = Random(seed)
    ids = [i for i in range(len(board.faces)) if board.live >> i & 1]
    pool = [board.faces[i] for i in ids]
    rng.shuffle(pool)
    a, b = rng.sample(free, 2)
    faces = list(board.faces)
    faces[a] = pool.pop()
    partner = next(i for i,f in enumerate(pool) if group(f)==group(faces[a]))
    faces[b] = pool.pop(partner)
    for i in ids:
        if i not in (a,b):
            faces[i] = pool.pop()
    return replace(board, faces=tuple(faces))


def simulate(data):
    board = generate(data['layout'],int(data['seed']),data['mode'])
    history = data['moves']
    if len(history)>172:
        raise ValueError
    for step,pair in enumerate(history):
        if pair == 'shuffle':
            board = reshuffle(board, f"{data['seed']}:{step}")
        else:
            board = board.remove(pair)
    hint = None
    status = board.outcome()
    if not status and data['agent'] != 'manual':
        name = data['agent']
        if name not in ('random','greedy','mcts','dfs'):
            raise ValueError
        try:
            hint = Agent(name,int(data['seed'])+len(history),{'dfs':1500,'mcts':10}.get(name,72)).choose(board)
        except TimeoutError:
            status = 'Search limit reached. Try another solver.'
        except Unsolvable:
            status = 'No solution from this position.'
    return dict(slots=board.slots,faces=board.faces,legal=board.moves(),hint=hint,status=status)


class Handler(BaseHTTPRequestHandler):
    def reply(self,body,mime):
        self.send_response(200)
        self.send_header('Content-Type',mime+'; charset=utf-8')
        self.send_header('Content-Length',str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if self.path=='/research':
            page = Path(__file__).with_name('research.html').read_text(encoding='utf8')
            live = Path(__file__).with_name('simulation.html').read_text(encoding='utf8')
            start = live.index('<script id="tile-art">')
            page = page.replace('<!--ART-->',live[start:live.index('</script>',start)+9])
            return self.reply(page.encode(),'text/html')
        if self.path.startswith('/export/'):
            try:
                _,_,uid,kind = self.path.split('/')
                if kind not in ('games.csv','games.jsonl','decisions.jsonl','summary.json'):
                    raise ValueError
                if not research.folder_for(uid).is_dir():
                    raise ValueError
            except ValueError:
                return self.send_error(404)
            self.send_response(200)
            self.send_header('Content-Type','application/octet-stream')
            self.send_header('Content-Disposition',f'attachment; filename="{uid[:8]}-{kind}"')
            self.end_headers()
            try:
                for line in research.export(uid,kind):
                    self.wfile.write(line.encode())
            except (ConnectionResetError,BrokenPipeError):
                pass
            return
        if self.path != '/':
            return self.send_error(404)
        self.reply(Path(__file__).with_name('simulation.html').read_bytes(),'text/html')

    def do_POST(self):
        try:
            size = int(self.headers.get('Content-Length',0))
            if self.path.startswith('/api/'):
                host = self.headers.get('Host','')
                if (host not in ('127.0.0.1:8765','localhost:8765') or
                        self.headers.get('Origin','http://'+host)!='http://'+host or
                        not 0<size<8192 or self.headers.get('Content-Type')!='application/json'):
                    return self.send_error(403)
                try:
                    result = research.api(self.path[5:],json.loads(self.rfile.read(size)))
                except (ValueError,TypeError,KeyError,OSError) as exc:
                    result = dict(error=str(exc) if type(exc)==ValueError else 'Invalid request')
                return self.reply(json.dumps(result).encode(),'application/json')
            if self.path!='/board' or not 0<size<4096 or self.headers.get('Content-Type')!='application/json':
                raise ValueError
            self.reply(json.dumps(simulate(json.loads(self.rfile.read(size)))).encode(),'application/json')
        except (ValueError,KeyError,TypeError,IndexError):
            self.send_error(400)


if __name__=='__main__':
    with ThreadingHTTPServer(('127.0.0.1',8765),Handler) as server:
        webbrowser.open('http://127.0.0.1:8765/')
        server.serve_forever()

