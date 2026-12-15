"""Surface, transport, and trial/commit regression checks for the oil board."""
import unittest

import numpy as np

from .oil import Board, Mark
from .painter import Painter


class Linen(unittest.TestCase):
    def test_ground_matches_solver(self):
        with Board(320, 100, solver="dense") as b:
            ground = b.ground.copy()
            self.assertGreater(float(ground.std()), 0.01)
            np.testing.assert_array_equal(ground, b.saved((0, 0, 320, 320))[:, :, 30])
        with Board(320, 100, solver="dense") as other:
            np.testing.assert_array_equal(ground, other.ground)

    def test_leveling_conserves_oil_and_pigment(self):
        with Board(320, 100, solver="dense") as b:
            def totals():
                layer = b.saved((0, 0, 320, 320))[:, :, :30].reshape(-1, 10).astype("d")
                return np.r_[layer[:, 0].sum(), layer[:, 0] @ layer[:, 1:]]

            def energy():
                gy, gx = np.gradient(b.depth + b.ground)
                return np.mean(gx**2 + gy**2)

            b.mark(Mark([(14, 50, 25), (50, 50, 25), (88, 50, 25)], "cb481a", tool="flat", load=125))
            initial, before = totals(), energy()
            b.wait(5)
            self.assertLess(energy(), before)
            np.testing.assert_allclose(totals(), initial, rtol=1e-5, atol=1e-6)
            self.assertLess(abs(b.ledger()["balance_ul"]), 1e-5)

    def test_regular_repeat(self):
        with Board(768, solver="dense") as b:
            b.mark(Mark([(100, 500, 65), (500, 500, 65), (900, 500, 65)], "58648a", tool="flat"))
            for image in [b.rgb, np.asarray(b.image())]:
                v = image[376:392, 220:550].mean((0, 2))
                t = np.arange(len(v))
                v = v - np.polyval(np.polyfit(t, v, 2), t)
                self.assertLess(2 * abs(np.mean(v * np.exp(0.97j * t))), 0.15)

    def test_artist_compares_before_rest(self):
        with Board(256, 100, solver="dense") as b:
            p = Painter(b, {"flat": {"width": 1.0, "samples": 3}}, ["cb481a"])
            m = Mark([(14, 50, 25), (50, 50, 25), (88, 50, 25)], "cb481a", tool="flat", load=125)
            loss = lambda rgb, depth: -float(np.square(depth.astype("d")).sum())
            self.assertEqual(p.choose("line", [m], loss, [0, 0, 100, 100]), 1)
            self.assertEqual(p.decisions[-1]["observed"], p.decisions[-1]["loss"][1])
            self.assertIsNone(p._pending_travel)
            self.assertNotEqual(p.decisions[-1]["observed"], loss(b.rgb, b.depth))
