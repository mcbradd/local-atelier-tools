"""Run with the Atelier Python environment after installing FFmpeg."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

import numpy as np
from PIL import Image

from take_review import atlas
from recipe_changes import changes

ROOT = Path(__file__).resolve().parents[1]


class Review(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)

    def run_cli(self, *args, ok=True):
        r = subprocess.run([sys.executable, ROOT / 'atelier.py', *args], cwd=self.root,
                           capture_output=True, text=True)
        self.assertEqual(r.returncode == 0, ok, r.stderr)
        return r

    def test_seed_and_protected_field(self):
        a, b = self.root/'a.json', self.root/'b.json'
        graph = {'7': dict(class_type='Sampler', inputs=dict(seed=42, text='private'))}
        a.write_text(json.dumps(graph))
        graph['7']['inputs']['seed'] += 1
        b.write_text(json.dumps(graph))
        self.assertEqual(changes(a,b), [dict(node='7', field='inputs.seed', change='modified')])
        graph['7']['inputs']['text'] = 'secret'
        b.write_text(json.dumps(graph))
        r = self.run_cli('changes','--baseline',a,'--input',b,'--only','seed',ok=False)
        self.assertIn('inputs.text',r.stdout)
        self.assertNotIn('secret',r.stdout+r.stderr)

    def test_layers(self):
        data = np.arange(96,dtype='uint8').reshape(4,6,4)
        data[:2,:3,3] = 0
        path = self.root/'sheet.png'
        Image.fromarray(data).save(path)
        report = atlas(path,self.root,2,2)
        self.assertEqual(report['empty'],[0])
        layers = np.fromfile(self.root/'layers.rgba',dtype='uint8').reshape(4,2,3,4)
        for i,layer in enumerate(layers):
            y,x = divmod(i,2)
            np.testing.assert_array_equal(layer,data[y*2:y*2+2,x*3:x*3+3])
        with self.assertRaises(ValueError):
            atlas(path,self.root,5,2)

    def test_review(self):
        def make(name, rate, sound):
            path = self.root/name
            subprocess.run(['ffmpeg','-v','error','-f','lavfi','-i',f'testsrc2=s=112x64:r={rate}',
                            '-f','lavfi','-i',sound,'-t','1','-c:v','libx264','-c:a','aac',path],check=True)
            return path
        clip = make('take.mp4',12,'anoisesrc=seed=22')
        silent = make('quiet.mp4',12,'anullsrc')
        mismatch = make('short.mp4',10,'anullsrc')
        args = ['review','--input',clip,'--baseline',silent,'--preview','--require-audio','--out','proof']
        self.run_cli(*args)
        report = json.loads((self.root/'proof/report.json').read_text())
        self.assertEqual(report['sampled'],[0,3,6,9,11])
        self.assertEqual(max(report['takes'][0]['thumbnail_mae'].values()),0)
        self.assertIsNone(report['takes'][0]['preview']['audio'])
        self.run_cli(*args,ok=False)
        for i,path in enumerate([silent, self.root/'proof/preview.mp4']):
            r = self.run_cli('review','--input',path,'--require-audio','--out',f'silent{i}',ok=False)
            self.assertIn('digitally silent',r.stderr)
        r = self.run_cli('review','--input',clip,'--baseline',mismatch,'--out','bad',ok=False)
        self.assertIn('Align before comparing',r.stderr)


if __name__ == '__main__':
    unittest.main()
