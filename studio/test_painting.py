import unittest
from .painting import plan_oil

def band(y, pigment):
    return dict(path=[[10,y,40],[155,y,40],[292,y,40]],tool='flat',load=46,
                pressure=.87,paint=pigment,other=None,part='sky',close=False)

class PaintingTests(unittest.TestCase):
    def setUp(self):
        self.rows=[band(100,'75a4b0'),band(134,'b2ded9')]
    def plan(self,n=3):
        return plan_oil(self.rows,n,{'sky':'atmosphere'})
    def test_connect(self):
        a,b,c=self.plan()
        self.assertEqual(c['action'],'blend')
        self.assertEqual(c['load'],0)
        self.assertGreater(c['path'][0][1],114)
        self.assertLess(c['path'][-1][1],114)
        self.assertLess(c['path'][-1][-1],c['path'][0][-1])
        self.assertEqual([a['path'],b['path']],[m['path'] for m in self.rows])
    def test_budget_and_order(self):
        self.assertEqual(len(self.plan(2)),2)
        with self.assertRaises(ValueError):self.plan(1)
        self.assertEqual(self.plan(),self.plan())
    def test_no_bridge(self):
        for row in (band(100,'b2ded9'),band(210,'b2ded9'),band(134,'75a4b0'),
                    dict(self.rows[-1],part='foreground')):
            self.rows[-1]=row
            self.assertEqual(len(self.plan()),2)
    def test_protection(self):
        self.assertEqual(len(plan_oil(self.rows,5,{'sky':'hard'})),2)
        d=band(104,'fffefc')
        d['path']=[[x,y,4] for x,y,w in d['path']]
        a=plan_oil([d],1)[0]
        self.assertEqual((a['action'],a['wipe']),('accent',1))
        d.update(wipe=.6,brush='user',load=0)
        a=plan_oil([d],1)[0]
        self.assertEqual((a['wipe'],a['load'],a['brush']),(.6,0,'user'))
