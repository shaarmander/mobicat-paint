"""Direct tests of contact, exchange and transport, independent of the lens."""
from dataclasses import replace
import unittest

import numpy as np

from .artist import PaintBox, Artist
from .oil import Board, Mark, spectrum


def strip(board, film=92):
    s = board.side
    cells = board.saved((0, 0, s, s))
    cells[:, :, 20] = film
    cells[:, :, 21:30] = spectrum("114674")
    cells[:, s//2-3:s//2+3, 21:30] = spectrum("fc872a")
    cells[:, :, 39:] = [.31, 54000, 1, .6, 10]
    board.saved((0, 0, s, s), cells)
    board.depth[:] = film
    return cells


def mass(layers):
    a = layers.reshape(-1,10).astype(float)
    return np.r_[a[:,0].sum(), a[:,0] @ a[:,1:]]


m = Mark([(6, 12, 9), (18, 12, 9)], "da5331", "round", load=73, pressure=1, pickup=.55)
box = (0, 0, 240, 240)


class Contact(unittest.TestCase):
    def test_no_pressure(self):
        with Board(240, solver="coupled") as b:
            start = strip(b)
            v = b.mark(replace(m, pressure=0))
            self.assertEqual(v.pickup + v.ink, 0)
            np.testing.assert_array_equal(start[:,:,:30], b.saved(box)[:,:,:30])

    def test_displacement_without_supply(self):
        with Board(240, solver="coupled") as b:
            start = strip(b)
            v = b.mark(replace(m, load=0, pickup=0))
            end = b.saved(box)
            self.assertEqual(v.pickup + v.ink, 0)
            self.assertGreater(b.depth.max(), 95)
            self.assertLess(b.depth.min(), 89)
            np.testing.assert_allclose(mass(start[:,:,:30]), mass(end[:,:,:30]), rtol=2e-6)
            self.assertGreater(-v.raw[:,:,5].min(), 2)

    def test_speed_pressure_and_body(self):
        def deposited(**kw):
            with Board(240, solver="coupled") as b:
                b.mark(replace(m, **kw))
                return b.volume()
        self.assertGreater(deposited(speed=25), 1.5 * deposited(speed=250))
        self.assertGreater(deposited(pressure=1.25), deposited(pressure=.4))
        self.assertGreater(deposited(body=.15), deposited(body=.9))
        self.assertGreater(deposited(load=120), deposited(load=30))

    def test_live_brush_and_pigment_ledger(self):
        with Board(240, solver="coupled") as b:
            start = strip(b)
            samples = []
            def capture(f):
                samples.append((f.phase, f.fibres[:,10].sum(), f.fibres[:,23].max(), f.cells[:,:,31].max()))
            v = b.mark(m, samples=12, capture=capture)
            self.assertEqual(len(samples),12)
            self.assertGreater(max(s[1] for s in samples), 0)
            self.assertEqual(samples[-1][1], 0)
            self.assertGreater(v.pickup,0)
            self.assertGreater(v.steps,100)
            self.assertEqual(v.fibres.shape,(276,32))
            self.assertGreater(np.ptp(v.fibres[:,1]), .001)
            old = mass(start[:,:,:30])+mass(v.initial_fibres[:,:10])
            new = mass(b.saved(box)[:,:,:30])+mass(v.fibres[:,:10])
            np.testing.assert_allclose(old,new,rtol=2.e-5)
            again = b.mark(replace(m, reload=False, load=0))
            np.testing.assert_array_equal(again.initial_fibres[:,:10],v.fibres[:,:10])

    def test_feedback(self):
        values=[]
        for compliance in (0., 1.):
            with Board(240, solver="coupled", compliance=compliance) as b:
                strip(b)
                f=[]
                v=b.mark(m,samples=3,capture=lambda v:f.append(v.fibres[:,23].copy()))
                values.append((f[1],v.raw[:,:,5].min(),b.depth.copy()))
        self.assertEqual(values[0][1],0)
        self.assertLess(values[1][1],0)
        self.assertGreater(abs(values[0][0]-values[1][0]).max(),1)
        self.assertGreater(abs(values[0][2]-values[1][2]).max(),1)

    def test_preview_and_callback_rollback(self):
        with Board(240, solver="coupled") as b:
            before=b.saved(box)
            v=b.mark(m,trial=True)
            self.assertFalse(b.brushes)
            np.testing.assert_array_equal(before,b.saved(box))
            def stop(_):
                raise ValueError("callback stopped")
            with self.assertRaisesRegex(ValueError,"callback stopped"):
                b.mark(m,samples=1,capture=stop)
            np.testing.assert_array_equal(before,b.saved(box))
            final=b.mark(m)
            np.testing.assert_allclose(final.raw,v.raw,atol=2.e-5)

    def test_paintbox(self):
        with Board(240, solver="coupled") as b:
            a=Artist(b,book={"sample":1},supply=PaintBox(100))
            for use in [m,replace(m,reload=False),replace(m,paint="104ea4")]:
                a.apply(use)
                self.assertLess(abs(a.supply.ledger(b)['balance_ul']),5e-5)
