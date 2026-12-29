import json
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

import research as r


class Lab(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        mock = patch.multiple(r, ROOT=Path(directory.name), ACTIVE=None, CUSTOM=None)
        mock.start()
        self.addCleanup(mock.stop)
        self.config = dict(agents=['random','greedy'],layout='terrace',mode='solvable',
                           split='tune',trials=1,seed=0,count=1,dfs=1000,mcts=4,
                           live=False,calls=0,model='')

    def test_paired_dataset(self):
        job = r.Job(self.config)
        job.run()
        self.assertEqual(job.state,'finished')
        data = r.api('stats',dict(id=job.id))
        self.assertEqual(data['paired']['greedy minus random']['n'],1)
        self.assertEqual(data['boards'][0]['seed'],-1)
        decisions = [json.loads(line) for line in r.export(job.id,'decisions.jsonl')]
        self.assertEqual(len(decisions),data['decisions'])
        for item in decisions:
            self.assertEqual(len(item['tiles']),144-item['step']*2)
            self.assertIn(item['action'],item['legal'])
        self.assertEqual(len(list(r.export(job.id,'games.csv'))),2)
        self.assertEqual(r.api('status',dict(id=job.id))['completed'],2)

    def test_custom(self):
        module = SimpleNamespace(VERSION='test-v1',create=lambda seed: lambda b:b.moves()[0])
        with patch.object(r,'CUSTOM','example'), patch.object(r,'import_module',return_value=module):
            job = r.Job(dict(self.config,agents=['custom']))
            job.run()
            self.assertEqual(job.rows[0]['model_version'],'test-v1')
            self.assertGreater(job.rows[0]['moves'],0)

    def test_model_budget(self):
        cfg = dict(self.config,agents=['openai'],model='offline-test',calls=1)
        with patch.dict(r.os.environ,OPENAI_API_KEY='offline-test'), patch.object(
                r.Agent,'request',lambda self,prompt: json.dumps(
                    {'pair':json.loads(prompt.split('}. ',1)[1])['legal'][0]})):
            with self.assertRaises(ValueError):
                r.Job(cfg)
            job = r.Job(dict(cfg,confirm=True))
            job.run()
            self.assertEqual(job.calls,0)
            self.assertEqual(job.rows[0]['moves'],1)
            self.assertEqual(job.rows[0]['outcome'],'timeout')

    def test_cancel_and_validation(self):
        job = r.Job(dict(self.config,count=10000))
        job.stop.set()
        job.run()
        self.assertEqual(job.state,'stopped')
        with self.assertRaises(ValueError):
            r.Job(dict(self.config,count=10000,trials=5))
        with self.assertRaises(ValueError):
            r.folder_for('../other')

    def test_profile(self):
        board = r.generate()
        self.assertEqual(r.profile(board,0),r.profile(board,0))

