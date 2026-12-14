"""A live canvas is the fixture, including wet paint and robot state."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
import numpy as np
from practice.takes import poses
from .easel import Easel
from .director import Artist,Goal,verify
from .experience import Notebook
from .vision import describe,response,hierarchy

class Feedback(unittest.TestCase):
    def setUp(self):
        work=TemporaryDirectory()
        self.addCleanup(work.cleanup)
        self.root=Path(work.name)
        self.db=self.root/'test.db'

    def test_preview_isolation_and_frame_log(self):
        with Easel(self.root/'live',64,'123654') as s:
            wet=s.mark('246b88',14,7,32,35,31,59,32)
            high=s.mark('ffea97',4,8,32,52,33,tool='round')
            thin=s.mark('ffea97',4,8,32,52,33,tool='round',flow=6)
            s.apply(wet)
            start=s.look()
            strong=s.look(high)
            proposed=s.look(thin)
            held=s.look()
            verify(start,held)
            self.assertEqual(start.frame+1,held.frame)
            self.assertGreater(response(start,strong,(12,29,50,35),'ffea97')['raise_um'],
                               response(start,proposed,(12,29,50,35),'ffea97')['raise_um'])
            verify(strong,s.look(high))
            s.apply(thin)
            verify(proposed,s.look())
            self.assertNotIn(high,s.score.read_text())
            self.assertNotIn('preview',s.score.read_text())
            self.assertTrue(np.any(proposed.mobile>0))
        records=np.array(list(poses(s.scene)))
        self.assertEqual(set(records[records[:,1]==1,0]),{1,2})
        self.assertEqual(records[-1,1],0)
        self.assertIn('relative mass error',s.log.read_text())

    def test_group_or_keep(self):
        with Easel(self.root/'compare',64,'122f4b') as s:
            a=Artist(s,Notebook(self.db),'test')
            box=(10,26,52,37)
            def loss(p):return max(0,.8-describe(p,box)['value'])
            bright=s.mark('fff3c2',7,6,29,56,29)+s.mark('fff3c2',7,56,34,6,34)
            dark=s.mark('071121',9,10,32,56,32)
            decision=a.edit('lift',loss,{'group':bright,'other':dark},box=box)
            self.assertEqual(decision['choice'],'group')
            self.assertEqual(decision['strokes'],2)
            for crop in decision['crops'].values():self.assertTrue((s.folder/crop).is_file())
            held=s.look()
            for metric in (lambda p:1,lambda p:0,loss):
                self.assertEqual(a.edit('stop',metric,{'dark':dark})['choice'],'keep')
            verify(held,s.look())
            self.assertGreater(hierarchy(held,box,(10,10,52,20))['value_gap'],.2)
            result=a.choose(Goal('rest',box,0,4),'040711',7,8,30,55,32,flows=(100,0))
            self.assertEqual(result['chosen'],0)
            self.assertIsNone(result['lesson'])
            verify(held,s.look())

    def test_reopen_and_reject(self):
        goal=Goal('reflection',(15,30,48,35),.32,10,'retain blue')
        with Easel(self.root/'first',64,'143f5a') as s:
            a=Artist(s,Notebook(self.db),'shore')
            s.apply(s.mark('236580',16,2,32,60,32))
            r=a.choose(goal,'ffeaae',4,7,31,57,33)
            self.assertIsNotNone(r['lesson'])
        book=Notebook(self.db)
        ctx=r['context']
        self.assertEqual(book.recall(ctx)[0]['flow'],r['chosen'])
        for bad in [dict(task='pinlight'),dict(brush='edge'),dict(wet=0),
                    dict(light=0,value=1,amount=0)]:
            self.assertEqual(book.recall({**ctx,**bad}),[])
        with Easel(self.root/'second',64,'153752') as s:
            b=Artist(s,book,'fold')
            s.apply(s.mark('236080',16,3,32,60,33))
            t=b.choose(goal,'ffedbb',4,9,33,55,32,flows=(),learn=False)
            self.assertEqual(t['source']['source'],'shore')
            self.assertEqual(t['chosen'],r['chosen'])
            self.assertEqual(len(t['errors']),1)
        book.export(self.root/'records')
        self.assertEqual(len(json.loads((self.root/'records/lessons.json').read_text())),1)
        book.version='other-build'
        self.assertEqual(book.recall(ctx),[])

    def test_validation(self):
        with self.assertRaises(ValueError):Goal('bad',(0,0,1,1),.3,float('nan'))
        with self.assertRaises(ValueError):Easel(self.root/'invalid',28,'000000\npreview')
        with Easel(self.root/'control',28) as s:
            with self.assertRaises(ValueError):s.look('look 1 1 1\n')
            with self.assertRaises(ValueError):s.apply('preview\n')
            with self.assertRaises(ValueError):s.look().image((26,10,29,20))
            with self.assertRaises(ValueError):s.mark('ffffff',4,1,1,12,13,flow=120)
            with self.assertRaises(ValueError):
                Artist(s,Notebook(self.db),'test').edit('bad',lambda p:float('nan'),{})
