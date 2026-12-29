import unittest
import json
from argparse import Namespace
from bench import game, summary
from engine import generate, replay


class Experiment(unittest.TestCase):
    def test_batch(self):
        args = Namespace(layout='canal',budget=2,mode='solvable',split='heldout')
        b = generate('canal')
        rows = [game(b,name,0,0,args,'test') for name in ['random','greedy','dfs','mcts','mock']]
        for r in rows:
            final = list(replay(b,json.loads(r['history'])))[-1]
            self.assertEqual(final.live.bit_count(),r['remaining_tiles'])
            self.assertEqual(final.outcome() or 'timeout',r['outcome'])
        self.assertEqual(len(summary(rows)['paired']),10)

