import unittest
from copy import deepcopy
from .painting import plan_oil
from .test_workflow import mark

def model(rows,**kw):
    return plan_oil(rows,technique='modeled',**kw)

class ModelingTests(unittest.TestCase):
    def test_edge_classes(self):
        rows=[mark(y=i*150,width=18,paint='fffaf2',edge=e) for i,e in
              enumerate(('soft','hard','broken','lost'),1)]
        original=deepcopy(rows)
        actions=model(rows,budget=4,preserve_order=True)
        self.assertEqual([m['action'] for m in actions],['turn','accent','comb','turn'])
        self.assertGreater(actions[0]['exchange'],actions[1]['exchange'])
        self.assertEqual(rows,original)
        with self.assertRaises(ValueError):model([mark(edge='typo')])
        with self.assertRaises(ValueError):plan_oil(rows,technique='typo')

    def test_priority_and_protection(self):
        rows=[mark(y=300,edge='lost')]+[mark(y=720,edge='broken',load=36) for _ in range(8)]
        result=model(rows,preserve_order=True)
        self.assertIn('scrub',[r['action'] for r in result])
        for r in result[len(rows):]:
            self.assertEqual(r['load'],0)
            y=[p[1] for p in r['path']]
            self.assertLess(min(y),300)
            self.assertGreater(max(y),300)
        # The last hard mark covers the candidate locations.
        self.assertEqual(len(model(rows+[mark(300,135,edge='hard')],preserve_order=True)),10)

    def test_overrides(self):
        m=mark(edge='soft',halftone='c09a77')
        n=mark(400,edge='soft',brush='hand',wipe=.5,exchange=.1)
        a,b=model([m,n],budget=2)
        self.assertEqual(a['other'],'c09a77')
        self.assertEqual((b['brush'],b['wipe'],b['exchange']),('hand',.5,.1))
        self.assertEqual(model([mark(part='Ground')])[0]['action'],'stain')
        self.assertEqual(model([m],style='layered'),plan_oil([m],style='layered'))
        self.assertEqual(len(model([m,m,dict(m,edge='lost')],budget=2)),2)

    def test_sweeps_are_optional(self):
        rows=[mark(y=200+i*55,width=25,edge='soft') for i in range(7)]
        self.assertEqual(len(model(rows,budget=7)),7)
        trial=model(rows,budget=8)
        self.assertEqual(len(trial),8)
        self.assertEqual(trial[-1]['action'],'soften')
        self.assertEqual(trial,model(rows,budget=8))
        self.assertEqual([m['path'] for m in trial if m['load']], [m['path'] for m in rows])

    def test_repeated_curls(self):
        marks=[mark(path=[[x,200,18],[x+44,151,22],[x+90,200,14]],paint='f2eecc')
               for x in (100,240,380)]
        result=model(marks,budget=3)
        self.assertTrue(result[2]['repeat'])
        self.assertLess(result[2]['load'],result[1]['load'])
        self.assertEqual([m['path'] for m in result],[m['path'] for m in marks])

    def test_explicit_controls_block_additions(self):
        seq=[mark(i*55,action='turn',speed=135) for i in range(1,6)]
        self.assertEqual(len(model(seq)),len(seq))
