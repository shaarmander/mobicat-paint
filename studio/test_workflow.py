import unittest
from .painting import plan_oil
from .workflow import inspect


def mark(y=225, width=62, **overrides):
    d = dict(path=[[100,y,width],[350,y,width],[850,y,width]],part='Glacier',
             paint='456789',load=48,pressure=.87,tool='filbert')
    return dict(d,**overrides)


class WorkflowTests(unittest.TestCase):
    def test_default_is_not_portrait_specific(self):
        base = mark()
        wet, = plan_oil([base])
        old, = plan_oil([base],style='layered')
        self.assertEqual(wet['action'],'turn')
        self.assertLess(wet['load'],old['load'])
        self.assertGreater(wet['exchange'],old['exchange'])
        self.assertEqual(old['action'],'block')
        self.assertEqual(base,mark())

    def test_control_and_sequence(self):
        locked = mark(330,brush='special',exchange=.05,wipe=.7)
        proposals = [mark(202,4),mark(),locked,mark(500,6),mark(460,32)]
        wet = plan_oil(proposals,styles={'Glacier':'hard'})
        self.assertEqual([d['action'] for d in wet],['turn','accent','manual','turn','accent'])
        self.assertEqual(wet[2]['exchange'],.05)
        self.assertEqual(wet[2]['brush'],'special')
        self.assertEqual(plan_oil(proposals,preserve_order=True)[0]['action'],'accent')
        self.assertEqual(plan_oil([mark(part='Ground')])[0]['action'],'stain')
        self.assertEqual(plan_oil([mark(action='rake')])[0]['action'],'comb')

    def test_complexity_not_repetition(self):
        ceiling = inspect([mark()])['budget']
        self.assertEqual(ceiling,inspect([mark()]*12)['budget'])
        other = mark(650,part='Water',paint='cd9546')
        self.assertGreater(inspect([mark(),other])['budget'],ceiling)
        report = {}
        self.assertEqual(len(plan_oil([mark()]*5,report=report)),1)
        self.assertEqual(report['duplicates_removed'],4)
        self.assertEqual(len(plan_oil([mark(close=True)]*2)),2)
        self.assertEqual(len(plan_oil([mark()]*2,style='layered')),2)

    def test_overlap_and_budget(self):
        report = {}
        marks = [mark(action='accent')]*26
        plan_oil(marks,report=report)
        self.assertTrue(report['warnings'])
        self.assertEqual(report['complexity']['peak_visits'],26)
        self.assertEqual(inspect([mark(load=0)]*26)['peak_visits'],0)
        with self.assertRaisesRegex(ValueError,'exceed'):
            plan_oil(marks,budget=10,report=report)
        self.assertEqual(report['budget'],10)
        with self.assertRaises(ValueError):
            plan_oil(marks,style='unknown')
