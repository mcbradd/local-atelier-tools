import json
from pathlib import Path
import subprocess
import sys
import unittest

from templates import templates


class Toolkit(unittest.TestCase):
    def test_graphs(self):
        models = json.loads(Path('scripts/models.json').read_text(encoding='utf-8-sig'))
        self.assertEqual(len(models), len({m['id'] for m in models}))
        for model in models:
            self.assertRegex(model['sha256'], '^[0-9a-f]{64}$')
            self.assertRegex(model['url'], r'^https://huggingface\.co/[^/]+/[^/]+/resolve/[a-f0-9]{40}/')
            self.assertGreater(model['size'], 0)
        self.assertEqual(set(templates()), {p.stem for p in Path('workflows').glob('*.json')})
        for name, graph in templates().items():
            self.assertEqual(json.loads(Path('workflows',name+'.json').read_text()), graph)
            self.assertTrue(any(n['class_type'].startswith('Save') for n in graph.values()))
            for node in graph.values():
                for value in node['inputs'].values():
                    if isinstance(value, list):
                        self.assertIn(value[0], graph)
                    if isinstance(value, str) and value.endswith('.safetensors'):
                        self.assertTrue(any(m['path'].endswith(value) for m in models), value)

    def test_offline(self):
        for args in [['--help'], ['guide'], ['changes','--help']]:
            subprocess.run([sys.executable,'atelier.py',*args],capture_output=True,check=True)
