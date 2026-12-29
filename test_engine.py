import unittest
from collections import Counter
from engine import Board, FACES, LAYOUTS, generate, replay, group


class Rules(unittest.TestCase):
    def test_inventory(self):
        self.assertEqual(Counter(Counter(FACES).values()), {4:34,1:8})
        self.assertEqual(Counter(map(group,FACES)).most_common(), [(k,4) for k in dict.fromkeys(map(group,FACES))])

    def test_geometry(self):
        b = Board(((0,0,0),(2,1,0),(4,0,0),(1,-1,1)),('B1',)*4,15)
        self.assertEqual(b.opened(),[2,3])
        self.assertEqual(Board(b.slots,b.faces,7).opened(),[0,2])
        self.assertIn(1,b.remove((2,3)).opened())
        with self.assertRaises(ValueError):
            b.remove((0,1))

    def test_replay(self):
        b = Board(tuple((0,i*2,0) for i in range(4)),('T1','T4','F2','F3'),15)
        self.assertEqual(list(replay(b,[(0,1),(3,2)]))[-1].outcome(),'win')
        self.assertEqual(Board(b.slots,b.faces,5).outcome(),'deadlock')
        for p in [(0,2),(0,0),(-1,2),(True,0),(4,1)]:
            with self.assertRaises(ValueError):
                b.remove(p)
        self.assertEqual(b.live,15)

    def test_verified_deals(self):
        self.assertNotEqual(generate(seed=-1),generate(seed=1))
        for layout in LAYOUTS:
            for mode in ['random','solvable']:
                for seed in range(5):
                    b = generate(layout,seed,mode)
                    self.assertEqual(b,generate(layout,seed,mode))
                    self.assertCountEqual(b.faces,FACES)
                    self.assertEqual(len(set(b.slots)),144)



    def test_separated_matches(self):
        from itertools import combinations
        for layout in LAYOUTS:
            for seed in range(10):
                board = generate(layout, seed)
                for i,j in combinations(range(144),2):
                    if group(board.faces[i]) == group(board.faces[j]):
                        x,y,_ = board.slots[i]
                        a,b,_ = board.slots[j]
                        self.assertGreater(max(abs(x-a),abs(y-b)),2)
