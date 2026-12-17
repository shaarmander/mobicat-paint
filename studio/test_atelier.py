import unittest
from pathlib import Path
from importlib.util import module_from_spec,spec_from_file_location
import numpy as np

spec=spec_from_file_location("mix",Path(__file__).resolve().parents[1]/"session/atelier.py")
mix=module_from_spec(spec)
spec.loader.exec_module(mix)

class AtelierTest(unittest.TestCase):
    def test_recipes(self):
        for c in mix.TUBES+('77645c','d7af91','222528','fffbea','00bedd'):
            a=mix.recipe(c)
            self.assertTrue(np.isfinite(a).all() and (a>=0).all())
            self.assertAlmostEqual(a.sum(),1)
            if c in mix.TUBES:np.testing.assert_allclose(a@mix.PIGMENTS,mix.spectrum(c),atol=.001)
    def test_anticipation(self):
        marks=[dict(tool='filbert',brush='light',load=36,paint=c,action='turn',
                    path=[[20,30,30],[72,45,22]]) for c in ('d7d7ce','e6cfc6','352118')]
        mix.arrange(marks)
        self.assertIsNot(marks[0]['gesture'],marks[1]['gesture'])
        self.assertEqual(marks[0]['gesture']['reserve'],1)
        self.assertEqual(marks[1]['gesture']['reserve'],0)
        self.assertNotEqual(marks[1]['brush'],marks[2]['brush'])
    def test_gestures(self):
        for t in ('flat','round','filbert','liner'):
            g=mix.gesture(dict(tool=t,path=[[0,0,24],[6,7,8]]))
            self.assertTrue(g['roll'][0]*g['roll'][-1]<0)
            self.assertTrue(g['force'][1]>g['force'][0]>g['force'][-1])
