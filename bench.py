import argparse
import csv
import json
from itertools import combinations
from pathlib import Path
from statistics import mean, pstdev
from time import perf_counter
from uuid import uuid4
from agents import Agent, NAMES, PROVIDERS, PROMPT, Unsolvable
from engine import generate, LAYOUTS, VERSION


def game(board,name,seed,trial,args,experiment,observe=None,custom=None):
    start = perf_counter()
    external = name in PROVIDERS[1:]
    agent_seed = seed*1000003+trial
    a = custom or Agent(name,agent_seed,args.budget,args.model if external else None)
    history, times = [], []
    error = None
    while not (result := board.outcome()):
        if observe:
            observe(history)
        if external and args.calls <= 0:
            result = 'timeout'
            break
        if external:
            args.calls -= 1
        tick = perf_counter()
        try:
            pair = a.choose(board)
            board = board.remove(pair)
            history.append(pair)
        except TimeoutError:
            result = 'timeout'
        except Unsolvable:
            result = 'unsolvable'
        except ValueError:
            result = 'invalid_action'
        except Exception as exc:
            result = 'error'
            error = type(exc).__name__
        finally:
            times.append((perf_counter()-tick)*1000)
        if result:
            break
    tokens = a.tokens or [None,None]
    return dict(experiment_id=experiment,game_id=uuid4().hex,agent=name,model_version=a.model,
                layout=args.layout,board_seed=seed,generation_mode=args.mode,generator_version=VERSION,
                split=args.split,trial=trial,agent_seed=agent_seed,outcome=result,initial_tiles=144,
                remaining_tiles=board.live.bit_count(),tiles_cleared=len(history)*2,moves=len(history),
                invalid_decisions=int(result=='invalid_action'),decision_time_ms=sum(times),
                decisions=len(times),total_runtime_ms=(perf_counter()-start)*1000,
                search_nodes_or_rollouts=a.effort,input_tokens=tokens[0],output_tokens=tokens[1],
                API_cost_usd=None if external else 0,prompt_version=PROMPT if name in PROVIDERS else None,
                temperature=0 if external else None,retries=0,max_tokens=128 if external else None,
                request_timeout_s=30 if external else None,budget=args.budget if name in ('dfs','mcts') else
                args.cap if external else 72,information_mode='full',error=error,
                history=json.dumps(history),latencies_ms=json.dumps(times))


def summary(rows):
    stats, paired, wins = {}, {}, {}
    for name in sorted(set(r['agent'] for r in rows)):
        games = [r for r in rows if r['agent']==name]
        n = len(games)
        counts = {k:sum(r['outcome']==k for r in games) for k in
                  ['win','deadlock','unsolvable','timeout','invalid_action','error']}
        wins[name] = {(r['board_seed'],r['trial']):int(r['outcome']=='win') for r in games}
        p = counts['win']/n
        z = 1.96
        interval = [(p+z*z/(2*n)+s*z*((p*(1-p)+z*z/(4*n))/n)**.5)/(1+z*z/n) for s in (-1,1)]
        def total(k):
            vals = [r[k] for r in games]
            return None if None in vals else sum(vals)
        decisions = total('decisions')
        completed = sum(counts[k] for k in ('win','deadlock','unsolvable'))
        cost = total('API_cost_usd')
        rates = [mean(v for (_,t),v in wins[name].items() if t==trial)
                 for trial in sorted(set(r['trial'] for r in games))]
        stats[name] = dict(games=n,counts=counts,rates={k:v/n for k,v in counts.items()},
            win_ci95=interval,trial_win_sd=pstdev(rates) if len(rates)>1 else None,
            cleared=total('tiles_cleared'),initial=144*n,clearance=total('tiles_cleared')/(144*n),
            decisions=decisions,invalid_rate=counts['invalid_action']/decisions if decisions else None,
            ms_per_game=total('total_runtime_ms')/n,
            ms_per_decision=total('decision_time_ms')/decisions if decisions else None,
            effort=total('search_nodes_or_rollouts'),input_tokens=total('input_tokens'),
            output_tokens=total('output_tokens'),completed=completed,
            cost_per_completed=cost/completed if completed and cost is not None else None)
    for a,b in combinations(wins,2):
        diff = [wins[a][k]-wins[b][k] for k in wins[a].keys() & wins[b].keys()]
        if not diff:
            continue
        paired[a+' minus '+b] = dict(n=len(diff),difference=mean(diff),a_only=diff.count(1),b_only=diff.count(-1))
    return dict(agents=stats,paired=paired)


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--layout',choices=LAYOUTS,default='terrace')
    p.add_argument('--mode',choices=['random','solvable'],default='solvable')
    p.add_argument('--split',choices=['tune','heldout'],default='heldout')
    p.add_argument('--agents',nargs='+',choices=NAMES,default=['random','greedy'])
    p.add_argument('--model')
    p.add_argument('--out',type=Path,default=Path('runs'))
    for key,value in dict(seed=0,count=1,trials=1,budget=16,calls=0).items():
        p.add_argument('--'+key,type=int,default=value)
    args = p.parse_args()
    args.cap = args.calls
    if min(args.count,args.trials,args.budget)<1 or args.seed<0 or len(set(args.agents))!=len(args.agents):
        p.error('Use positive counts and budget, nonnegative seed and distinct agents')
    external = set(args.agents)&set(PROVIDERS[1:])
    if external and (len(external)>1 or not args.model or args.calls<1):
        p.error('Choose one external provider with --model and explicit --calls cap')
    uid = uuid4().hex
    folder = args.out/uid
    folder.mkdir(parents=True)
    rows = []
    for i in range(args.seed,args.seed+args.count):
        seed = i if args.split=='heldout' else -1-i
        board = generate(args.layout,seed,args.mode)
        for t in range(args.trials):
            for name in args.agents:
                rows.append(game(board,name,seed,t,args,uid))
    report = summary(rows)
    for key,data in [('games',rows),('summary',report)]:
        (folder/(key+'.json')).write_text(json.dumps(data,indent=2),encoding='utf8')
    with (folder/'games.csv').open('w',newline='',encoding='utf8') as f:
        writer = csv.DictWriter(f,fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    from report import render
    render(folder,rows,report['agents'])
    print(folder)
    for name,s in report['agents'].items():
        print(name,s['counts'],round(s['clearance'],3))


if __name__ == '__main__':
    main()



