"""Select local brush passages without changing stroke order or pigment."""
import math
from pathlib import Path
import csv
import numpy as np


def select(marks, maximum=8):
    """Find groups of nearby strokes under one fixed lens, spread across the study."""
    candidates = []
    for first in range(len(marks)):
        for count in (4, 3, 2):
            run = marks[first:first + count]
            if len(run) < count or any(m.get('part') != run[0].get('part') for m in run):
                continue
            if any(m['tool'] not in ('liner','round','filbert','flat') or
                   m.get('action') == 'stain' for m in run):
                continue
            if sum(m['load'] > 0 for m in run) < 2:
                continue
            points = np.array([p for m in run for p in m['path']], float)
            lo = np.min(points[:,:2] - .42 * points[:,2:], axis=0)
            hi = np.max(points[:,:2] + .42 * points[:,2:], axis=0)
            dx, dy = hi - lo
            field = math.ceil(max(86, dx * 1.19, dy * .65))
            if field > 310 or min(lo) < -10 or max(hi) > 1010:
                continue
            center = (lo + hi) / 2
            margin = np.array([.51, 1.02]) * field + 2
            x, y = np.clip(center, margin, 1000 - margin)
            if abs(x-center[0]) > .32*field or abs(y-center[1]) > .72*field:
                continue
            length = sum(math.dist(a[:2], b[:2]) for m in run
                         for a,b in zip(m['path'], m['path'][1:]))
            if length < 22:
                continue
            colors = [bytes.fromhex(m['paint']) for m in run if m['load']>0]
            contrast = max(math.dist(a,b) for a in colors for b in colors)
            score = (count + min(1.25,contrast/260) + min(length / field, 2) + 1.1 * any(m.get('close') for m in run)
                     + .4 * min(1, points[:,2].max()/15))
            candidates.append((score, dict(part=run[0].get('part','Detail'),
                                            ids=list(range(first, first+count)),
                                            x=round(x), y=round(y), width=field)))
    chosen = []
    # One shot per passage first. Prefer new locations and avoid rapid cuts.
    while candidates and len(chosen) < maximum:
        def value(item):
            score, c = item
            for other in chosen:
                if abs(other['ids'][0]-c['ids'][0]) < len(marks)/10:
                    score -= .73
                if other['part'] == c['part']:
                    score -= 2
                if math.hypot(c['x']-other['x'], c['y']-other['y']) < 84:
                    score -= 1.2
            return score
        _, best = max(candidates, key=value)
        chosen.append(best)
        spacing = max(3, len(marks)//27)
        candidates = [(s,c) for s,c in candidates
                      if c['ids'][0] > best['ids'][-1] + spacing or
                      c['ids'][-1] < best['ids'][0] - spacing]
    return sorted(chosen, key=lambda c:c['ids'][0])


def resolve(groups, folder=Path('.')):
    """Map planned IDs to accepted IDs after the solver rejects any dry passes."""
    with (folder/'decisions.csv').open() as f:
        indices = [int(row['index']) for row in csv.DictReader(f)]
    with (folder/'balance.csv').open() as f:
        ledger = list(csv.DictReader(f))
    result = []
    for group in groups:
        ids = [indices[i] for i in group['ids'] if indices[i] >= 0]
        if len(ids) < 2:
            continue
        changed = []
        for i in ids:
            def colors(suffix):
                pixels = np.memmap(folder/f'patch{i}{suffix}', mode='r', dtype='u1', offset=16)
                return pixels.reshape(-1,8)[::11,:3].astype('i2')
            delta = np.max(np.abs(colors('b') - colors('a')), axis=1)
            if float(ledger[i]['fresh_ul']) > 0 and (delta > 9).sum() >= 12:
                changed.append(i)
        if len(changed) >= 2:
            result.append(dict(group, ids=ids, visible=changed))
    return result
