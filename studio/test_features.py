import unittest
from .features import select


def mark(x, y, part='leaf', **kw):
    return dict(dict(part=part,paint='123456',tool='round',load=52,path=[[x,y,24],[x+70,y+52,6]]),**kw)


class FeatureTests(unittest.TestCase):
    def test_groups_and_coordinates(self):
        marks=[mark(100+i*10,250) for i in range(4)]
        marks.extend([mark(600,530,'fruit') for i in range(5)])
        shots=select(marks)
        self.assertEqual([s['part'] for s in shots],['leaf','fruit'])
        self.assertLess(shots[0]['x'],300)
        self.assertGreater(shots[1]['x'],550)
        self.assertEqual(shots,select(marks))
        self.assertEqual(select([mark(10,20)]),[])

    def test_bounds(self):
        self.assertFalse(select([mark(50,200),mark(800,200)]))
        self.assertFalse(select([mark(200,200,load=0),mark(200,200)]))
        self.assertFalse(select([mark(400,500,tool='cloth')]*5))
        self.assertFalse(select([mark(400,500,action='stain')]*5))
        self.assertLessEqual(len(select([mark(450,500)]*500)),8)

    def test_high_contrast_passage(self):
        rows=[mark(250,250) for i in range(8)]
        rows+= [mark(610,600,'eye',paint=c) for c in ['fbe9b0','28122c','e0b8ac','ffffff']]
        self.assertEqual(select(rows,maximum=1)[0]['part'],'eye')
