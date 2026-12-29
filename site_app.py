from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import json
from random import Random
from dataclasses import replace
from engine import group
import webbrowser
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
        if self.path != '/':
            return self.send_error(404)
        self.reply(Path(__file__).with_name('simulation.html').read_bytes(),'text/html')

    def do_POST(self):
        try:
            size = int(self.headers.get('Content-Length',0))
            if self.path!='/board' or not 0<size<4096 or self.headers.get('Content-Type')!='application/json':
                raise ValueError
            self.reply(json.dumps(simulate(json.loads(self.rfile.read(size)))).encode(),'application/json')
        except (ValueError,KeyError,TypeError,IndexError):
            self.send_error(400)


if __name__=='__main__':
    with ThreadingHTTPServer(('127.0.0.1',8765),Handler) as server:
        webbrowser.open('http://127.0.0.1:8765/')
        server.serve_forever()

