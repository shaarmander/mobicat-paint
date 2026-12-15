import json
import tempfile
import unittest
from dataclasses import replace
from pathlib import Path

import numpy as np

from .arm import Arm
from .exhibit import PALETTES
from .medium import ferrule, reflectance, relight, use
from .oil import Board, Mark
from .painter import Painter
from .reference import place, solve

pull = Mark([(14, 40, 7), (48, 42, 27), (87, 43, 20)], "e36531", load=88)
cross = Mark([(48, 9, 12), (55, 78, 16)], "3677bb", "flat", load=94, pickup=0.64)


class Study(unittest.TestCase):
    def test_counts(self):
        for tool, n in zip(["liner", "round", "filbert", "flat"], [19, 276, 1260, 1616]):
            g, _shape = ferrule(tool)
            self.assertEqual(g.shape, (n, 13))
            self.assertTrue(np.all(g[:, 3] <= g[:, 2]))
            self.assertTrue(np.all(g[:, 5:].view("i") < n))
            self.assertTrue(np.all(g[1:, 0] >= g[:-1, 0]))

    def test_rollback(self):
        for mode in ("dense", "fine"):
            with Board(160, 100, solver=mode) as b:
                b.mark(pull)
                old = b.saved((0, 0, 160, 160))
                v = b.mark(cross, trial=True)
                np.testing.assert_array_equal(old, b.saved((0, 0, 160, 160)))
                np.testing.assert_array_equal(v.raw, b.mark(cross).raw)
                self.assertTrue(np.isfinite(b.depth).all())
                self.assertLess(abs(b.ledger()["balance_ul"]), 1e-5)
                self.assertGreater(v.pickup, 0.001)

    def test_modes(self):
        data = {}
        for mode in ("guide", "dense", "fine"):
            with Board(144, 100, solver=mode) as b:
                b.mark(pull)
                b.mark(cross)
                data[mode] = b.depth.copy()
        self.assertGreater(np.max(abs(data["guide"] - data["dense"])), 10.0)
        self.assertLess(np.mean(abs(data["fine"] - data["dense"])), 1.0)

    def test_joints(self):
        a = Arm()
        firm, s = a.solve(pull, "red", 2)
        weak, t = replace(a, grip=0.06).solve(pull, "red", 2)
        self.assertLess(weak.pressure, firm.pressure)
        self.assertGreater(t.slip, s.slip)
        self.assertTrue(t.solve(cross, "blue", 1)[0].robot["reset"])
        self.assertEqual(a.tool, "")
        actions = [f[-1] for f in s.solve(cross, "blue", 1)[0].robot["travel"]]
        self.assertEqual(
            [op for op in actions if op != "move"], ["park", "take", "wipe", "wipe", "load", "land"]
        )
        for sample in firm.robot["force"]:
            self.assertLessEqual(sample[1], a.friction * sum(sample[5:]) + 1e-5)
            self.assertLessEqual(abs(sample[4]), 0.052)
        with Board(170, 100, solver="dense") as b:
            self.assertLess(b.mark(weak, trial=True).ink, b.mark(firm).ink)

    def test_aging(self):
        with Board(128, 100, solver="dense") as b:
            b.mark(use(pull, "earth", "impasto"))
            v = b.ledger()
            warm = np.array(relight(b, light=(-0.18, 0.14, 1)))
            cool = np.array(relight(b, light=(-0.18, 0.14, 1), age_h=120))
            self.assertGreater(np.abs(warm.astype(float) - cool).max(), 1)
            self.assertEqual(b.ledger(), v)
            wipe = replace(pull, load=0, tool="cloth", pickup=1.0)
            now = b.mark(wipe, trial=True).pickup
            b.wait(86400 * 3)
            self.assertGreater(now, 0.01)
            self.assertLess(b.mark(wipe, trial=True).pickup, now * 0.01)
            for effect in ["glaze", "impasto", "scumble"]:
                b.mark(use(cross, "blue", effect))
            self.assertLess(abs(b.ledger()["balance_ul"]), 1e-5)
            with self.assertRaises(ValueError):
                b.wait(-1)

    def test_pigment_import(self):
        with tempfile.TemporaryDirectory() as d:
            f = Path(d) / "drawdown.csv"
            np.savetxt(f, np.c_[np.arange(410, 671, 10), np.full(27, 0.5)], delimiter=",")
            np.testing.assert_allclose(reflectance(f), 0.25)
            f.write_text("450,0.7\n500,0.4")
            with self.assertRaises(ValueError):
                reflectance(f)

    def test_transfer(self):
        m = Mark(
            [(482, 500, 1), (491, 499, 1.5), (501, 497, 1.5), (517, 504, 1)],
            "a0252f",
            "liner",
            52,
            0.68,
            speed=48,
        )
        profile = solve(m)
        with Board(512, solver="dense") as b:
            trial = place(b, m, profile, True)
            self.assertEqual(b.number, 0)
            hit = place(b, m, profile)
            self.assertGreater(hit.ink, 0)
            np.testing.assert_array_equal(hit.raw, trial.raw)
            self.assertLess(abs(b.ledger()["balance_ul"]), 1.0e-6)

    def test_journal(self):
        with Board(152, 1000, solver="dense") as b, tempfile.TemporaryDirectory() as d:
            a = Painter(b, {"filbert": {"samples": 3, "width": 1}}, PALETTES["Citrus"].split())
            m = replace(pull, path=[(100, 300, 30), (534, 370, 42)])
            before = a.arm
            self.assertEqual(a.choose("omit", [m], lambda *_: 1, (80, 180, 610, 450)), 0)
            self.assertEqual(a.arm, before)
            self.assertEqual(b.number, 0)
            a.apply(m)
            dest = Path(d) / "next.json"
            a.save(dest)
            self.assertEqual(json.loads(dest.read_text())["filbert"]["samples"], 4)
            a.consider(replace(m, paint="fff5d2"), strength=0.92)
            self.assertAlmostEqual(a.supply.ledger(b)["balance_ul"], 0, places=4)

    def test_proposals(self):
        with Board(192, solver="dense") as b:
            a = Painter(b, {"liner": {"samples": 3, "width": 1}}, PALETTES["Nocturne"].split())
            args = ((100, 100, 900, 900), "f3eaaa")
            self.assertEqual(a.suggest(*args), [])
            a.apply(Mark([(165, 225, 12), (500, 399, 98), (824, 591, 19)], "19233e"))
            before = a.arm, b.ledger()
            proposals = a.suggest(*args, focus=(400, 380))
            self.assertEqual((a.arm, b.ledger()), before)
            self.assertGreaterEqual(len(proposals), 1)
            self.assertTrue(all(100 <= v <= 900 for m in proposals for row in m.path for v in row[:2]))
            a.consider(proposals[0])
            self.assertEqual(len(a.decisions), 1)
