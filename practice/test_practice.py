"""Controlled regressions for inverse marks, instrumentation and fork isolation."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
import numpy as np
from .brushes import Move, fingerprint
from .plan import Intent, PracticeBook, uncalibrated, profile
from .measure import footprint, station, THRESHOLD, rgb
from .train import trial,short_trial

PATH=[[476,500],[524,500]]

class Instrument(TestCase):
    def test_known_width(self):
        blank=np.full((384,384,4),220,dtype=float)
        black=blank.copy()
        black[184:200,:,0:3]=0
        observed=footprint(blank,black,PATH,'000000')
        np.testing.assert_allclose(observed['widths'],1,atol=.04)
        self.assertEqual(observed['continuity'],1)
        self.assertFalse(observed['clipped'])
        empty=footprint(blank,blank,PATH,'000000')
        self.assertEqual(max(empty['widths']),0)

    def test_input_validation(self):
        with self.assertRaises(ValueError):Intent((1,0,2))
        with self.assertRaises(ValueError):Intent((1,1,2),'missing')
        with self.assertRaises(ValueError):Move('pen').gesture(PATH,'bad')
        with self.assertRaises(ValueError):Move('pen').gesture([[10,10]]*2,'123456')

    def test_stale(self):
        with TemporaryDirectory() as tmp:
            p=Path(tmp)/'book'
            p.write_text(json.dumps(dict(profile='stale',version=1)))
            with self.assertRaises(ValueError):PracticeBook(p)

class Native(TestCase):
    def test_native_session(self):
        with TemporaryDirectory() as tmp, station() as run:
            dest=Path(tmp)
            (dest/'swatches').mkdir()
            m=Move('edge')
            single=m.gesture(PATH,'124066')
            first=run('dry',single)[-1]
            two=run('dry',m.gesture(PATH,'124066','eb3414'))[-1]
            # Same dose and same stroke. Side loading must actually split
            # the colour, without financing a second stroke with extra oil.
            self.assertAlmostEqual(first[0][2],two[0][2],delta=.01)
            self.assertGreater(abs(two[1][174:187,190,0].mean()-
                                   two[1][197:210,190,0].mean()),100)
            run('wet',single)
            again=run('dry',single)[-1]
            for a,b in zip(first,again):np.testing.assert_array_equal(a,b)
            rows=[trial(run,(i,('dry',x,'single'),dest)) for i,x in enumerate([
                Move('round'),m,Move('edge',roll=60),Move('tip',pressure=.98)])]
            short=[short_trial(run,('tip','even',.98,d)) for d in (6,12,18,26)]
            bookfile=dest/'catalog.json'
            bookfile.write_text(json.dumps(dict(profile=fingerprint(),version=1,
                                               swatches=rows,short=short)))
            book=PracticeBook(bookfile)
            # A new path on a clean canvas and a new pigment, never fed back.
            artist=[[477,497],[488,500],[501,501],[514,499],[526,494]]
            target=Intent((2.25,)*3)
            errors=[]
            for planner in [uncalibrated,book.plan]:
                cmd=planner(target,artist).actions('183b70')
                (_,a),(_,b)=run('dry',cmd)
                out=footprint(a,b,artist,'183b70')
                errors.append(abs(profile(out['widths'])-target.widths).mean())
            self.assertLess(errors[1],errors[0])
            end=[]
            for d in (5,8,10,15,21):
                path=[[500-d/2,500],[500+d/2,500]]
                plan=book.plan(Intent((.38,)*3),path)
                pair=[]
                for points in [path,plan.path]:
                    ink='c78126'
                    (_,u),(_,v)=run('dry',plan.move.gesture(points,ink))
                    value=np.linalg.norm((u-v)[:,:,:3],axis=2)
                    limit=THRESHOLD*np.linalg.norm(u[:,:,:3]-rgb(ink),axis=2)
                    xs=np.flatnonzero((value>limit).any(axis=0))
                    pair.append(np.max(abs((xs[[0,-1]]+.5)/4-48-[-d/2,d/2]))*.25)
                end.append(pair)
            self.assertLess(max(v[1] for v in end),.20)
            self.assertLess(np.mean(end,axis=0)[1],np.mean(end,axis=0)[0])
            print('Peak endpoint error in mm',np.max(end,axis=0))
