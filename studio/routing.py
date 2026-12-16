"""Plan wet-on-wet passages without adding pixel correction strokes."""
from math import dist, isfinite
from statistics import median

def length(mark):
    p = mark['path']
    return sum(dist(a[:2], b[:2]) for a, b in zip(p, p[1:]))

def bounds(mark):
    # Each Catmull–Rom piece lies in its cubic Bezier control hull.
    # Bound width as well as position, including overshoot at the ends.
    pts = mark['path']
    if len(pts) < 2 or any(len(p) != 3 or not all(map(isfinite, p)) or p[2] <= 0 for p in pts):
        raise ValueError("Expected finite points with positive brush widths")
    if not length(mark):
        raise ValueError("No travel")
    hull = list(pts)
    for i, (b,c) in enumerate(zip(pts, pts[1:])):
        a, d = pts[max(i-1, 0)], pts[min(i+2, len(pts)-1)]
        hull.append([y + (z-x)/6 for x,y,z in zip(a,b,c)])
        hull.append([y + (z-x)/6 for x,y,z in zip(d,c,b)])
    x,y,w = zip(*hull)
    r = max(w)*.55 + 3
    return min(x)-r, min(y)-r, max(x)+r, max(y)+r

def overlap(a,b):
    return a[0]<=b[2] and b[0]<=a[2] and a[1]<=b[3] and b[1]<=a[3]

def cost(a, b):
    if a is None:
        return 0
    return (dist(a['path'][-1][:2], b['path'][0][:2])
            + 85*(a['tool'] != b['tool']) + 25*(a['paint'] != b['paint']))

def travel(marks):
    return sum(cost(a,b) for a,b in zip(marks, marks[1:]))

def route(passages, budget):
    """Respect section order, overlapping strokes and the direction of each pull.

    Cost units are quarter mm. Tool and color penalties approximate reload time.
    The stroke budget is a ceiling. Exceeding it calls for re-composition.
    """
    groups = list(filter(bool, map(list, passages)))
    if sum(map(len, groups)) > budget:
        raise ValueError("Over budget. Simplify the passage before routing.")
    result = []
    for k, group in enumerate(groups):
        boxes = [bounds(m) for m in group]
        waiting = {i:{j for j in range(i) if overlap(boxes[i], boxes[j])}
                   for i in range(len(group))}
        before = result[-1:]
        after = groups[k+1][:1] if k+1 < len(groups) else []
        ordered = []
        prev = before[0] if before else None
        while waiting:
            i = min((i for i,v in waiting.items() if not v),
                    key=lambda i:(cost(prev, group[i]), i))
            prev = group[i]
            ordered.append(prev)
            del waiting[i]
            for v in waiting.values():
                v.discard(i)
        if travel(before+ordered+after) < travel(before+group+after):
            group = ordered
        result.extend(group)
    return result

def summary(marks):
    marks = list(marks)
    sizes = [length(m)*.25 for m in marks]
    return dict(strokes=len(sizes), median_mm=round(median(sizes),2) if sizes else 0,
                below_2mm=sum(v<2 for v in sizes), paint_m=round(sum(sizes)/1000,2),
                lift_m=round(sum(dist(a['path'][-1][:2], b['path'][0][:2])
                                 for a,b in zip(marks, marks[1:]))/4000,2),
                tool_changes=sum(a['tool']!=b['tool'] for a,b in zip(marks,marks[1:])))

def assign_tools(marks, options):
    """Choose tools by dynamic programming, preserving order and paint.

    options(mark) maps compatible tools to nonnegative penalties. A tool
    change costs one unit. Use a single candidate for a pinned brush.
    """
    if not marks:
        return []
    costs = {None:0}
    back = []
    for mark in marks:
        choices = options(mark)
        if not choices or any(not isfinite(v) or v < 0 for v in choices.values()):
            raise ValueError("Expected compatible brushes and finite nonnegative costs")
        next_costs, prev = {}, {}
        for tool in sorted(choices):
            src = min(costs, key=lambda t:costs[t] + int(t is not None and t != tool))
            next_costs[tool] = costs[src] + int(src is not None and src != tool) + choices[tool]
            prev[tool] = src
        back.append(prev)
        costs = next_costs
    chosen = min(costs, key=costs.get)
    result = []
    for prev, mark in zip(reversed(back), reversed(marks)):
        result.append(dict(mark, tool=chosen))
        chosen = prev[chosen]
    return result[::-1]


def studio_brushes(mark):
    """Compatible racks for the swept oil study. Pin macro shots to a filbert."""
    width = max(p[2] for p in mark["path"])
    if mark.get("close"):
        return {"filbert": 0}
    if width > 62:
        return {"flat": 0}
    if width < 4.3:
        return {"round": 0}
    options = {"filbert": max(0,12-width)*.05}
    if width <= 22:
        options["round"] = max(0,width-13)*.05
    if width > 23:
        options["flat"] = max(0,51-width)*.01
    return options


def plan(marks, budget, brushes=None):
    """Keep consecutive 'part' labels together. Reindex only if supplied."""
    from itertools import groupby
    groups = [list(g) for _,g in groupby(marks, key=lambda m:m.get("part"))]
    ordered = route(groups, budget)
    if brushes:
        ordered = assign_tools(ordered, brushes)
    return [dict(m,index=i) if "index" in m else m for i,m in enumerate(ordered)]


def main():
    import argparse
    import json
    import sys
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", help="Authored JSON lines in quarter mm")
    parser.add_argument("--budget", required=True, type=int)
    parser.add_argument("--studio-brushes", action="store_true",
                        help="Allow rack changes on the swept oil study")
    args = parser.parse_args()
    with open(args.source, encoding="utf-8") as f:
        marks = [json.loads(line) for line in f if line.strip()]
    out = plan(marks, args.budget, studio_brushes if args.studio_brushes else None)
    print(json.dumps({"before":summary(marks), "after":summary(out)}),file=sys.stderr)
    for mark in out:
        print(json.dumps(mark, separators=(",",":")))


if __name__ == "__main__":
    main()
