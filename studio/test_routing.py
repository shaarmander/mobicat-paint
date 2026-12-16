import itertools
import unittest
from .routing import assign_tools, bounds, plan, route, studio_brushes, summary, travel


def pull(x, part=0, w=6):
    return dict(path=[[x,100,w],[x+10,100,w]], paint="89744a",
                part=part, tool="round")


class Routing(unittest.TestCase):
    def test_preserves_order_and_direction_on_wet_paint(self):
        strokes = [pull(2), pull(400), pull(409), pull(51), pull(57)]
        out = plan(strokes, 5)
        self.assertCountEqual(strokes, out)
        self.assertLess(out.index(strokes[1]),out.index(strokes[2]))
        self.assertLess(out.index(strokes[3]),out.index(strokes[4]))
        self.assertLess(travel(out),travel(strokes))
        self.assertEqual(out,plan(strokes,5))

    def test_boundaries_and_original_indices(self):
        strokes = [dict(pull(x, p),index=100+i) for i,(x,p) in
                   enumerate([(10,0),(300,0),(20,1),(14,0)])]
        out = plan(strokes,4)
        self.assertEqual([s["part"] for s in out],[0,0,1,0])
        self.assertEqual([s["index"] for s in out],list(range(4)))
        self.assertEqual(strokes[0]["index"],100)

    def test_safe_rejection(self):
        with self.assertRaises(ValueError):
            plan([pull(1),pull(2)],1)
        for bad in [pull(1,w=-1),pull(float("nan")),dict(path=[[0,0,2]]*2)]:
            with self.assertRaises(ValueError):
                bounds(bad)
        with self.assertRaises(ValueError):
            assign_tools([pull(3)],lambda m:{})
        self.assertEqual(route([iter([])],0),[])
        self.assertEqual(summary([])["strokes"],0)

    def test_overshoot(self):
        m = dict(path=[[0,0,3],[0,100,3],[50,100,3],[50,0,3]])
        self.assertGreater(bounds(m)[3],112.5)

    def test_pinned_contacts(self):
        marks = [pull(0,w=103),dict(pull(0,w=4),close=True),pull(0,w=3)]
        out = assign_tools(marks,studio_brushes)
        self.assertEqual([m["tool"] for m in out],["flat","filbert","round"])
        self.assertTrue(all(m["tool"]=="round" for m in marks))

    def test_tool_cost_matches_exhaustive_search(self):
        marks = [pull(10,w=w) for w in (5,9,14,16,23,34,39,61,75)]
        choices = list(map(studio_brushes, marks))
        def score(seq):
            return sum(a!=b for a,b in zip(seq,seq[1:])) + sum(c[t] for c,t in zip(choices,seq))
        best = min(map(score,itertools.product(*choices)))
        self.assertAlmostEqual(score([m["tool"] for m in assign_tools(marks,studio_brushes)]),best)

    def test_units(self):
        m = [pull(0),pull(50)]
        self.assertEqual(summary(m)["median_mm"],2.5)
        self.assertEqual(summary(m)["lift_m"],.01)
