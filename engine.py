from dataclasses import dataclass, replace
from functools import cache
from itertools import combinations
from random import Random

VERSION = 1
ORDINARY = [s+str(i) for s in 'BCM' for i in range(1,10)] + 'East South West North Red Green White'.split()
FACES = tuple(f for f in ORDINARY for _ in range(4)) + tuple(s+str(i) for s in 'FT' for i in range(1,5))
LAYOUTS = {'terrace': [(12,8),(8,5),(4,2)], 'canal': [(16,7),(8,4)]}


def group(face):
    return face[0] if face[0] in 'FT' else face


@cache
def blockers(slots):
    result = []
    for x,y,z in slots:
        top = left = right = 0
        for j,(a,b,c) in enumerate(slots):
            if abs(y-b) >= 2:
                continue
            if c > z and abs(x-a) < 2:
                top |= 1 << j
            if c == z and a == x-2:
                left |= 1 << j
            if c == z and a == x+2:
                right |= 1 << j
        result.append((top,left,right))
    return tuple(result)


@dataclass(frozen=True)
class Board:
    slots: tuple
    faces: tuple
    live: int

    def opened(self):
        m = self.live
        return [i for i,(t,l,r) in enumerate(blockers(self.slots))
                if m & (1<<i) and not t&m and not (l&m and r&m)]

    def moves(self):
        buckets = {}
        for i in self.opened():
            buckets.setdefault(group(self.faces[i]), []).append(i)
        return [p for ids in buckets.values() for p in combinations(ids,2)]

    def remove(self, pair):
        i,j = pair
        free = self.opened()
        if (type(i) != int or type(j) != int or i == j or i not in free
                or j not in free or group(self.faces[i]) != group(self.faces[j])):
            raise ValueError('Illegal pair')
        return replace(self, live=self.live ^ (1<<i) ^ (1<<j))

    def outcome(self):
        if not self.live:
            return 'win'
        return None if self.moves() else 'deadlock'


def replay(board, pairs):
    yield board
    for pair in pairs:
        board = board.remove(pair)
        yield board


def generate(layout='terrace', seed=0, mode='solvable'):
    layers = LAYOUTS[layout]
    w,h = layers[0]
    slots = tuple((2*x+w-a,2*y+h-b,z) for z,(a,b) in enumerate(layers)
                  for y in range(b) for x in range(a))
    rng = Random(seed if seed >= 0 else f'tune:{seed}')
    faces = list(FACES)
    mask = (1<<len(slots))-1
    if mode == 'random':
        rng.shuffle(faces)
        return Board(slots,tuple(faces),mask)
    if mode != 'solvable':
        raise ValueError(mode)
    # Clear the highest remaining layer first. Each row has two ends or
    # one singleton, so an even nonempty layer always offers two slots.
    blank = Board(slots,tuple(['B1']*len(slots)),mask)
    witness = []
    pairs = []
    for i in range(0,len(faces),4):
        block = faces[i:i+4]
        rng.shuffle(block)
        pairs.extend([block[:2],block[2:]])
    rng.shuffle(pairs)
    for a,b in pairs:
        free = blank.opened()
        z = slots[free[-1]][2]
        i,j = rng.sample([k for k in free if slots[k][2] == z],2)
        witness.append((i,j))
        blank = blank.remove((i,j))
        faces[i],faces[j] = a,b
    board = Board(slots,tuple(faces),mask)
    if list(replay(board,witness))[-1].live:
        raise RuntimeError('Incomplete witness')
    return board

