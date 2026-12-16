"""Moving-window conservation, continuity, hair and blade controls."""
from dataclasses import replace
from pathlib import Path
import tempfile
import unittest

import numpy as np

from .oil import Board, Mark
from .sheet import Sheet
from .test_coupled import strip, mass
from .adapt14 import refine

brush=Mark([(6,12,8),(18,12,8)],'ce6942','round',load=86,pressure=1.4,pickup=.52)
box=(0,0,240,240)


class Studio14(unittest.TestCase):
    def test_depth_and_joints(self):
        with Board(240,solver='studio') as b:
            start=strip(b)
            samples=[]
            v=b.mark(brush,samples=10,capture=lambda f:samples.append(f.fibres.copy()))
            self.assertGreater(v.active_bricks,0)
            self.assertGreater(abs(samples[4][:,34:56:3]).max(),1.e-7)
            self.assertGreater(np.std(samples[4][:,32:56:3],axis=1).max(),1.e-5)
            self.assertGreater(np.max([f[:,56].max() for f in samples]),0)
            self.assertEqual(v.fibres[:,10].max(),0)
            old=mass(start[:,:,:30])+mass(v.initial_fibres[:,:10])
            end=mass(b.saved(box)[:,:,:30])+mass(v.fibres[:,:10])
            np.testing.assert_allclose(old,end,rtol=2e-5)

    def test_steel_edge(self):
        with Board(240,solver='studio') as b:
            strip(b)
            initial=b.volume()
            v=b.mark(replace(brush,tool='knife',load=0,pickup=.8))
            self.assertGreater(v.pickup,.01)
            self.assertLess(b.volume(),initial)
            self.assertLess(abs(initial+v.ink-v.pickup-b.volume()),1.e-5)
            self.assertEqual(v.fibres[:,32:56].max(),0)

    def test_solver_controls(self):
        with Board(240,solver='studio') as b:
            a=b.mark(replace(brush,pressure=0),trial=True)
            self.assertEqual(a.ink+a.pickup,0)
            slow=b.mark(replace(brush,speed=25),trial=True)
            fast=b.mark(replace(brush,speed=250),trial=True)
            self.assertGreater(slow.ink,fast.ink)
            self.assertEqual(b.volume(),0)

    def test_refinement(self):
        with Board(240,120,solver='dense') as b:
            v=refine(b,replace(brush,path=[(56,60,8),(65,60,8)]))
            self.assertLess(abs(v.ink-v.pickup-b.volume()),1.e-5)
            self.assertEqual(b.number,1)

    def test_sheet(self):
        m=Mark([(486,500,3),(514,500,3)],'eb6231','liner',load=90,pressure=1.17)
        with tempfile.TemporaryDirectory() as folder:
            f=Path(folder)/'canvas.db'
            with Sheet(f,window=256) as b:
                self.assertEqual(b.side,10000)
                u=b.mark(m,trial=True)
                self.assertEqual(b.volume(),0)
                self.assertEqual(b.clock,0)
                self.assertFalse(b.board.brushes)
                v=b.mark(m)
                self.assertGreater(v['windows'],1)
                self.assertEqual(u,v)
                self.assertAlmostEqual(b.volume(),v['deposited_ul']-v['picked_ul'],places=6)
                b.mount(4870,4860)
                a=b.board.saved((0,0,256,256))
                self.assertGreater(np.min(b.board.depth[:,30:-40].max(0)),0)
                old=b.board.brushes['liner'].copy()
            with Sheet(f,window=256) as b:
                b.mount(4870,4860)
                np.testing.assert_array_equal(old,b.board.brushes['liner'])
                np.testing.assert_array_equal(a,b.board.saved((0,0,256,256)))
                b.mount(4900,4900)
                np.testing.assert_array_equal(a[40:,30:,30],b.board.ground[:216,:226])

    def test_sheet_export(self):
        from PIL import Image
        with tempfile.TemporaryDirectory() as tmp:
            f=Path(tmp)/'canvas.db'
            with Sheet(f,mm=10,window=256) as s:
                s.mark(Mark([(9,20,3),(32,20,3)],'f97a63','liner',load=112))
                s.export_png(Path(tmp)/'sheet.png')
                s.export_png(Path(tmp)/'crop.png',(192,136,182,142))
                with Image.open(Path(tmp)/'sheet.png') as full, Image.open(Path(tmp)/'crop.png') as crop:
                    self.assertEqual(full.size,(400,400))
                    np.testing.assert_array_equal(np.asarray(full)[136:278,192:374],np.asarray(crop))
