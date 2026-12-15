import tempfile
import unittest
from dataclasses import replace
from pathlib import Path

import numpy as np

from tuft.strokes import score
from tuft.test_tuft import number, run

from .artist import (
    Artist,
    PaintBox,
    Rack,
    Reservoir,
    Style,
    luminance,
    palette_session,
    practice,
)
from .calibrate import bend
from .oil import PROFILES, Board, Mark, color, memory, spectrum

red = Mark([(12, 40, 5), (41, 42, 27), (85, 38, 12)], "c83e24")
cross = Mark([(50, 10, 9), (45, 80, 20)], "2a4569", "flat", pickup=0.8)


class Oil(unittest.TestCase):
    def test_rollback_and_replay(self):
        with Board(160, 100) as b:
            b.mark(red)
            state = b.saved((0, 0, 160, 160))
            ledger = b.ledger(), dict(b.sets), b.clock
            seen = b.mark(cross, trial=True)
            self.assertEqual(ledger, (b.ledger(), b.sets, b.clock))
            np.testing.assert_array_equal(state, b.saved((0, 0, 160, 160)))
            real = b.mark(cross)
            np.testing.assert_array_equal(seen.raw, real.raw)
            self.assertGreater(real.pickup, 0)
            self.assertGreater(np.std(real.guides[1, :, 1]), 0.02)
            self.assertLess(real.raw[:, :, 5].min(), 0)

    def test_film(self):
        with Board(200, 100) as b:
            for i in range(5):
                b.mark(replace(red, other="f7bb4d", roll=i * 6))
                b.mark(cross)
            wet = b.saved((0, 0, 200, 200))[:, :, [0, 10, 20]]
            self.assertGreater(np.count_nonzero(np.min(wet, axis=2) > 0), 150)
            np.testing.assert_allclose(wet.sum(axis=2), b.depth, atol=1e-4)
            self.assertTrue(np.all(wet >= 0))
            self.assertLess(abs(b.ledger()["balance_ul"]), 2.0e-5)
            self.assertTrue(np.isfinite(b.depth).all())

    def test_yield_and_lift(self):
        with Board(144, 100) as b:
            b.mark(red)
            wipe = replace(red, tool="cloth", load=0, pickup=1.0)
            self.assertEqual(b.mark(replace(wipe, yield_pa=1e5), trial=True).pickup, 0)
            v = b.mark(wipe)
            self.assertGreater(v.pickup, 0.01)
            self.assertEqual(v.ink, 0)
            self.assertLess(abs(b.ledger()["balance_ul"]), 1e-6)

    def test_pigment(self):
        a = spectrum("ed6920")
        np.testing.assert_allclose(a, spectrum(np.c_[a * 2, np.full(9, 2)]))
        with self.assertRaises(ValueError):
            spectrum(np.zeros((9, 2)))
        self.assertNotEqual(color(a), color(a[::-1]))
        x = Reservoir(a, 25)
        y = Reservoir("212daa", 40)
        with self.assertRaises(ValueError):
            x.transfer(y, 26)
        other = y.k.copy()
        x.transfer(y, 10)
        np.testing.assert_allclose(y.k, (10 * a + 40 * other) / 50)
        self.assertEqual(x.ul, 15)

    def test_supply(self):
        with Board(156, 100) as b:
            r = Rack()
            r.dip("filbert", Reservoir("ff1010", 0.04), 0.04)
            v = r.carry(b, red)
            self.assertGreater(v.ink, 0.038)
            self.assertLessEqual(v.ink, 0.04)
            self.assertAlmostEqual(b.volume() + r.tools["filbert"].ul, 0.04, places=7)
        frames = []
        _, ink, stats = palette_session(frames.append)
        self.assertEqual(len(frames), 5)
        self.assertLess(abs(stats["balance_ul"]), 1.0e-5)
        self.assertGreater(stats["steps"][3]["lifted_ul"], 0)
        self.assertGreater(stats["steps"][4]["placed_ul"], 0)
        self.assertEqual(len(ink), 9)

    def test_finite_session(self):
        with Board(128, 100) as b:
            stock = PaintBox(0.1)
            a = Artist(b, book={"test": {}}, supply=stock)
            self.assertGreater(a.apply(red).ink, 0.09)
            self.assertLess(a.apply(cross).ink, 0.001)
            v = stock.ledger(b)
            self.assertGreaterEqual(v["remaining_ul"], 0)
            self.assertLess(abs(v["balance_ul"]), 2.0e-6)
            self.assertEqual(v["tool_changes"], 2)

    def test_no_credit_for_a_rejected_trial(self):
        with Board(128, 100) as b:
            stock = PaintBox(25)
            a = Artist(b, book={"test": {}}, supply=stock)
            a.apply(red)
            a.apply(red)
            start = stock.ledger(b)
            a.choose("no change", [red, cross], lambda *_: 0, (4, 4, 90, 90))
            self.assertEqual(start, stock.ledger(b))
            self.assertLess(abs(start["balance_ul"]), 2.0e-6)

    def test_choices(self):
        with Board(192, 100) as b, tempfile.TemporaryDirectory() as folder:
            a = Artist(b, book={"test": {}})
            m = replace(red, tool="liner", load=21)

            def black(rgb, h):
                return luminance(rgb).mean()

            k = a.choose("lid", [replace(m, paint="ffffff"), m], black, (25, 37, 60, 44))
            self.assertEqual(k, 2)
            self.assertEqual(a.choose("lid", [replace(m, paint="ffffff")], black, (25, 37, 60, 44)), 0)
            self.assertEqual(b.number, 1)
            path = Path(folder) / "style.json"
            a.learn_style().write(path)
            self.assertEqual(Style.read(path).apply(m).load, 10.5)
            self.assertEqual(a.decisions[0]["observed"], a.decisions[0]["loss"][k])

    def test_practice(self):
        book = practice()
        v = np.array([x for tool in book.values() for x in tool["holdout"]])
        self.assertEqual(len(v), 12)
        err = abs(v[:, 1:] - v[:, 0, None]).mean(axis=0)
        self.assertLess(err[1], err[0])

    def test_profile(self):
        self.assertEqual(PROFILES["bend"], bend())
        self.assertGreater(memory(11, 10), memory(11, 0.2))
        self.assertEqual(memory(0, 10), 0)
        for name in ["liner", "round", "filbert", "flat"]:
            p = PROFILES[name]
            self.assertEqual(p["frames"], 12)
            self.assertEqual(len(p["curve"]), 64)
            self.assertAlmostEqual(np.mean(p["curve"]), 1, places=4)

    def test_bounds(self):
        with Board(72, 100) as b:
            for m in [
                replace(red, path=[[1, 5, 5]]),
                replace(red, pressure=-1),
                replace(red, load=float("inf")),
                replace(red, speed=0),
            ]:
                with self.assertRaises(ValueError):
                    b.mark(m)
        with self.assertRaises(RuntimeError):
            b.mark(red)

    def test_compose(self):
        from .compose import plan_study

        a = plan_study(practice(136), Style(), 4)
        self.assertGreater(a[0][0], a[-1][0])
        self.assertEqual(len({p.palette for _, p in a}), 3)
        self.assertEqual(len({p.tool for _, p in a}), 2)

    def test_device_layout(self):
        text = score("point")
        a = run(text, MOBICAT_COUPLING="adaptive")
        b = run(text, MOBICAT_COUPLING="adaptive", MOBICAT_TEST_RODS="1")
        self.assertEqual(a.returncode, 0, a.stderr)
        self.assertEqual((a.stderr, a.stdout), (b.stderr, b.stdout))

    def test_wet_contacts(self):
        for wet in [0, 0.58]:
            p = run(score("point", cohesion=wet), MOBICAT_COUPLING="adaptive", MOBICAT_AUDIT_CONTACTS="1")
            self.assertEqual(p.returncode, 0, p.stderr)
            self.assertEqual(number(p.stderr, "bridges_made=") > 0, wet > 0)
            self.assertEqual(number(p.stderr, "continued=") > 0, wet > 0)
            self.assertLess(number(p.stderr, "settled_peak_um="), 1.1)
            self.assertLess(number(p.stderr, "relative mass error "), 1.0e-5)
