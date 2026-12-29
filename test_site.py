import unittest
from site_app import simulate


class Simulation(unittest.TestCase):
    def test_interaction(self):
        data = dict(layout='terrace',seed=0,mode='solvable',agent='greedy',moves=[])
        initial = simulate(data)
        self.assertIn(initial['hint'],initial['legal'])
        data['moves'].append(initial['hint'])
        data['agent'] = 'manual'
        after = simulate(data)
        self.assertIsNone(after['hint'])
        self.assertNotIn(initial['hint'],after['legal'])
        data['moves'].append(initial['hint'])
        with self.assertRaises(ValueError):
            simulate(data)


    def test_shuffle(self):
        data = dict(layout='canal',seed=0,mode='random',agent='manual',moves=[])
        before = simulate(data)
        data['moves'] = ['shuffle']
        after = simulate(data)
        self.assertTrue(after['legal'])
        self.assertEqual(after,simulate(data))
        self.assertCountEqual(before['faces'],after['faces'])
        self.assertNotEqual(before['faces'],after['faces'])
