import unittest
from agents import Agent, Unsolvable, NAMES
from engine import Board, generate


class Solvers(unittest.TestCase):
    def test_actions(self):
        b = Board(((0,0,0),(2,0,0)),('F1','F2'),3)
        for name in NAMES[:5]:
            self.assertEqual(b.remove(Agent(name,1,4).choose(b)).live,0)

    def test_limits(self):
        with self.assertRaises(TimeoutError):
            Agent('dfs',0,1).choose(generate())
        with self.assertRaises(Unsolvable):
            Agent('dfs',0,10).choose(Board(((0,0,0),(2,0,0)),('F1','T2'),3))

