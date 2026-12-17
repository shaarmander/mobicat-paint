"""Plan a square easel study from ordered marks in quarter millimeters."""
from itertools import groupby
import math
import numpy as np
from .routing import bounds


DEFAULT_STYLE = 'wet'
STYLES = ('wet', 'layered')


def footprint(mark, size=80):
    """Unique touched cells per pull on a coarse board, not deposited thickness."""
    mask = np.zeros((size, size), dtype=bool)
    pts = np.array(mark['path'], dtype=float) * size / 1000
    for p, q in zip(pts, pts[1:]):
        # Sample the centerline at half-cell intervals, with interpolated diameter.
        n = max(1, math.ceil(2 * math.dist(p[:2], q[:2])))
        x, y, w = np.linspace(p, q, n+1).T
        radius = np.maximum(w / 2, .71)
        r = min(size, math.ceil(radius.max()))
        off = np.arange(-r, r+1)
        i = np.floor(x[:, None, None]).astype(int) + off[None, None, :]
        j = np.floor(y[:, None, None]).astype(int) + off[None, :, None]
        inside = (i >= 0) & (j >= 0) & (i < size) & (j < size)
        inside &= (i+.5-x[:, None, None])**2 + (j+.5-y[:, None, None])**2 <= radius[:, None, None]**2
        sample, row, col = np.nonzero(inside)
        mask[j[sample,row,0], i[sample,0,col]] = True
    return mask


def inspect(marks, style=DEFAULT_STYLE):
    from .painting import at, color
    coverage = np.zeros((80,80), dtype=np.int32)
    parts, hues, directions, regions = set(), set(), set(), set()
    for m in marks:
        bounds(m)
        if m['load'] <= 0 or m.get('supply_ul') == 0:
            continue
        mask = footprint(m)
        coverage += mask
        # Count spatially distinct colors and directions, not raw candidate count.
        x,y,_ = at(m,.5)
        cell = (int(x//125), int(y//125))
        tone = tuple((color(m)//48).astype(int))
        a,b = m['path'][0], m['path'][-1]
        angle = round(6*math.atan2(b[1]-a[1],b[0]-a[0])/math.pi) % 6
        directions.add((cell,angle))
        regions.add((cell,tone))
        hues.add(tone)
        parts.add(m.get('part',''))
    # Avoid rewarding repeated hatching with a larger budget.
    complexity = (24 + 6*min(20,len(parts)) + 2*min(60,len(hues))
                  + len(regions) + len(directions))
    limit = min(950, complexity)
    if style == 'layered':
        limit = min(2000, math.ceil(2.5*limit))
    return dict(budget=limit, passages=len(parts), color_regions=len(regions),
                directional_regions=len(directions), mean_visits=round(float(coverage.mean()),3),
                peak_visits=int(coverage.max()),
                area_above_12=round(float((coverage>12).mean()),5))


def prepare(marks, style, budget, report, preserve_order):
    from .painting import width
    if style not in STYLES:
        raise ValueError(f'Unknown oil style {style!r}')
    if not marks:
        raise ValueError('Empty study')
    rows = []
    for m in marks:
        bounds(m)
        if any(abs(x)>3000 or abs(y)>3000 or w>1500 for x,y,w in m['path']):
            raise ValueError('Check canvas units. Use quarter millimeters on a 1000 by 1000 board.')
        rows.append(dict(m, part=m.get('part','Body')))
    if style == 'wet' and not preserve_order:
        # Only group free marks within an authored passage. Explicit controls,
        # timing, softeners and featured strokes act as ordering barriers.
        def free(m):
            return (m['load'] > 0 and not m.get('close') and not m.get('shot') and
                    not {'action','brush','wipe','body','speed','exchange','wait_s','supply_ul'} & m.keys())
        arranged = []
        for (_, movable), run in groupby(rows, lambda m: (m['part'],free(m))):
            if not movable:
                arranged.extend(run)
                continue
            unique = {}
            for m in run:
                key = (m.get('tool'),m['paint'],m.get('other'),m.get('pressure'),m['load'],m.get('edge'),m.get('halftone'),
                       tuple(map(tuple,m['path'])))
                unique.setdefault(key,m)
            # Stable by width class. Preserve order among strokes of similar scale.
            arranged.extend(sorted(unique.values(), key=lambda m: (width(m)<48,width(m)<=8)))
        rows = arranged
    stats = inspect(rows, style)
    limit = stats['budget'] if budget is None else budget
    if not isinstance(limit,int) or limit < 1:
        raise ValueError('Expected a positive integer budget')
    warnings = []
    if stats['mean_visits'] > 5 or stats['area_above_12'] > .06 or stats['peak_visits'] > 24:
        warnings.append('Heavy overlap. Combine similar strokes or use a zero-load blend.')
    if len(rows)>limit:
        warnings.append('Over budget. Simplify the drawing or set an explicit budget.')
    if report is not None:
        report.update(style=style, complexity=stats, budget=limit, input_count=len(marks),
                      duplicates_removed=len(marks)-len(rows), warnings=warnings)
    if len(rows)>limit:
        raise ValueError(f'{len(rows)} authored strokes exceed {limit}. {warnings[-1]}')
    return rows,limit
