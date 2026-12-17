"""Artist tools must preserve the authored work and separate visual advice from input."""
import json
import os
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from PIL import Image
from .physical import configure
from .sketchbook import Sketchbook, calibration, geometry, journal, review


def mark(y=100):
    return dict(tool='round', paint='b93421', pressure=.75, load=45,
                path=[[100,y,16],[290,y,16]], part='fold')


class ArtistTools(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)

    def test_revise(self):
        book = Sketchbook(self.root/'history.jsonl')
        book.start('Follow the fold', physics={})
        rev = book.add('highlight', 'Find the crest', **mark())
        book.edit('highlight','Less paint',load=8)
        book.add('shadow','Darken the fold',**mark(200))
        book.note('Discarded a saturated green trial')
        book.remove('shadow','Enough contrast already')
        current = book.export(self.root/'new.json')
        old = book.export(self.root/'old.json',rev)
        self.assertEqual(len(current['marks']),1)
        self.assertEqual(current['marks'][0]['load'],8)
        self.assertEqual(old['marks'][0]['load'],45)
        original = book.path.read_bytes()
        with self.assertRaises(ValueError):
            book.edit('missing','Bad id',load=2)
        with self.assertRaises(ValueError):
            book.add('bad','Bad path',path=[])
        self.assertEqual(original,book.path.read_bytes())

    def test_variation(self):
        m = [mark(y) for y in range(50,350,50)]
        self.assertTrue(geometry(m)['fold']['review_repetition'])
        self.assertEqual(geometry(m)['fold']['median_width_mm'],4)
        self.assertFalse(geometry(m[:2])['fold']['review_repetition'])

    def test_reference_is_read_only(self):
        f = self.root
        Image.new('RGB',(80,80),'black').save(f/'native.ppm')
        Image.new('RGB',(70,70),'white').save(f/'ref.png')
        (f/'marks.jsonl').write_text(json.dumps(mark())+'\n')
        (f/'balance.csv').write_text('fresh_ul,pickup_ul,returned_ul\n1,0,0\n')
        original = (f/'native.ppm').read_bytes()
        a = review(f,[0,0,500,500],f/'ref.png')
        self.assertEqual(a['painting']['mean_rgb'],[0]*3)
        self.assertEqual(a['reference']['mean_rgb'],[255]*3)
        self.assertEqual(review(f,[0,700,900,950])['intersecting'],[])
        self.assertEqual((f/'native.ppm').read_bytes(),original)

    def test_journal_includes_rejection(self):
        f = self.root
        (f/'marks.jsonl').write_text(json.dumps(mark())+'\n')
        (f/'proposals.jsonl').write_text((f/'marks.jsonl').read_text()*2)
        (f/'plan.json').write_text('{"physics":true}')
        (f/'physics.csv').write_text('index,parcels\n0,76\n')
        (f/'decisions.csv').write_text('index,selected\n-1,-2\n0,1\n')
        (f/'balance.csv').write_text('index,fresh_ul\n0,1\n')
        (f/'native.ppm').write_bytes(b'example')
        journal(f)
        a,b = map(json.loads,(f/'journal.jsonl').read_text().splitlines())
        self.assertNotIn('committed', a)
        self.assertEqual(b['physics']['parcels'],'76')

    def test_physical_parameters(self):
        for bad in [dict(yield_pa=-2),dict(tilt_deg=91),dict(flow_s=float('nan')),
                    dict(pour_ul=2),dict(action='pour')]:
            with self.assertRaises(ValueError):
                configure(dict(marks=[dict(mark(),**bad)]))
        rows = configure(dict(marks=[dict(mark(),flow_s=1)]))
        self.assertEqual(rows[0]['flow_s'],1)
        p = self.root/'swatches.json'
        calibration(p)
        self.assertEqual(len(configure(json.loads(p.read_text()))),12)

    def test_default_easel_solver(self):
        root = Path(__file__).resolve().parents[1]
        for style, atelier in [('wet',False), ('layered',False), ('wet',True)]:
            with self.subTest(style=style, atelier=atelier):
                env = dict(os.environ, PYTHONPATH=str(root), MOBICAT_STYLE=style,
                           MOBICAT_ATELIER=str(int(atelier)))
                # Tide has neither a physics object nor per-mark material overrides.
                subprocess.run([sys.executable, root/'session/plan.py', '--input',
                                root/'examples/tide.json'], cwd=self.root, check=True,
                               env=env, stdout=subprocess.DEVNULL)
                plan = json.loads((self.root/'plan.json').read_text())
                self.assertEqual(plan['solver'], 'per-hair-oil-v1')
                self.assertEqual(plan['style'], style)
                self.assertEqual(bool(plan.get('atelier')), atelier)

    def test_ground_pour_retains_dose_and_action(self):
        from .painting import plan_oil
        m = dict(part='Ground', action='pour', paint='accdef', pour_ul=3,
                 path=[[110,110,11],[180,110,11]], flow_s=.1)
        for style in ('wet','layered'):
            planned = plan_oil(configure(dict(marks=[m])), style=style)
            self.assertEqual(planned[0]['action'], 'pour')
            self.assertEqual(planned[0]['pour_ul'], 3)
            self.assertEqual(planned[0]['flow_s'], .1)
