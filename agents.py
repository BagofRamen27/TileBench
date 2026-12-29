import json
import math
import os
from random import Random
from urllib.request import Request, urlopen

PROMPT = 'v1'
PROVIDERS = ('mock','openai','anthropic','google')
NAMES = ('random','greedy','dfs','mcts') + PROVIDERS


class Unsolvable(Exception):
    pass


class Node:
    def __init__(self, board):
        self.board = board
        self.todo = board.moves()
        self.children = {}
        self.n = self.total = 0

    def uct(self):
        def score(child):
            return child.total/child.n + math.sqrt(2*math.log(self.n)/child.n)
        return max(self.children.values(), key=score)


class Agent:
    def __init__(self,name,seed,budget,model=None):
        self.name = name
        self.rng = Random(seed)
        self.budget = budget
        self.model = model or name+'-v1'
        self.path = []
        self.seen = set()
        self.effort = 0
        self.tokens = [0,0] if name in PROVIDERS else None

    def choose(self,b):
        moves = b.moves()
        if self.name == 'random':
            return self.rng.choice(moves)
        if self.name == 'greedy':
            old = set(b.opened())
            def score(p):
                self.effort += 1
                after = b.remove(p)
                return len(after.moves()),len(set(after.opened())-old)
            self.rng.shuffle(moves)
            return max(moves,key=score)
        if self.name == 'dfs':
            if not self.path and not self.search(b):
                raise Unsolvable
            return self.path.pop()
        if self.name == 'mcts':
            return self.tree(b)
        if self.name in PROVIDERS:
            data = dict(tiles=[[i,f,*b.slots[i]] for i,f in enumerate(b.faces) if b.live>>i&1],
                        legal=moves)
            prompt = ('Clear Mahjong Solitaire. Tiles are [id,face,x,y,z], size 2x2. '
                      'F flowers and T seasons match within class. Plan ahead. '
                      'Choose one legal pair. Return only JSON {"pair":[id,id]}. '+json.dumps(data))
            answer = self.request(prompt)
            try:
                pair = json.loads(answer)['pair']
                if isinstance(pair,list) and len(pair)==2 and all(type(i)==int for i in pair):
                    return tuple(pair)
            except (ValueError,KeyError,TypeError):
                pass
            raise ValueError('Malformed decision')
        raise KeyError(self.name)

    def search(self,b):
        if not b.live:
            return True
        if b.live in self.seen:
            return False
        if self.effort >= self.budget:
            raise TimeoutError
        self.effort += 1
        self.seen.add(b.live)
        moves = b.moves()
        self.rng.shuffle(moves)
        for p in moves:
            if self.search(b.remove(p)):
                self.path.append(p)
                return True
        return False

    def tree(self,b):
        root = Node(b)
        for _ in range(self.budget):
            self.effort += 1
            node = root
            path = [root]
            while not node.todo and node.children:
                node = node.uct()
                path.append(node)
            if node.todo:
                p = node.todo.pop(self.rng.randrange(len(node.todo)))
                node.children[p] = node = Node(node.board.remove(p))
                path.append(node)
            state = node.board
            while moves := state.moves():
                state = state.remove(self.rng.choice(moves))
            reward = 1-state.live.bit_count()/b.live.bit_count()
            for n in path:
                n.n += 1
                n.total += reward
        return max(root.children,key=lambda p:(root.children[p].n,root.children[p].total))

    def request(self,prompt):
        if self.name == 'mock':
            return json.dumps({'pair':json.loads(prompt.split('}. ',1)[1])['legal'][0]})
        anthropic = self.name == 'anthropic'
        host = {'openai':'https://api.openai.com/v1/chat/completions',
                'google':'https://generativelanguage.googleapis.com/v1beta/openai/chat/completions',
                'anthropic':'https://api.anthropic.com/v1/messages'}[self.name]
        key = os.environ[self.name.upper()+'_API_KEY']
        headers = {'Content-Type':'application/json'}
        if anthropic:
            headers.update({'x-api-key':key,'anthropic-version':'2023-06-01'})
        else:
            headers['Authorization'] = 'Bearer '+key
        body = dict(model=self.model,temperature=0,max_tokens=128,
                    messages=[dict(role='user',content=prompt)])
        with urlopen(Request(host,json.dumps(body).encode(),headers),timeout=30) as response:
            obj = json.load(response)
        usage = obj.get('usage',{})
        fields = ('input_tokens','output_tokens') if anthropic else ('prompt_tokens','completion_tokens')
        for i,k in enumerate(fields):
            if self.tokens[i] is not None:
                self.tokens[i] = self.tokens[i]+usage[k] if k in usage else None
        return obj['content'][0]['text'] if anthropic else obj['choices'][0]['message']['content']

