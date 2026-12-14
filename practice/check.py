"""A held-out set of artist commands. Neither outcome changes the practice book."""
from dataclasses import asdict
from pathlib import Path
import argparse
import json
from PIL import Image
import numpy as np
from .measure import footprint, parallel, telemetry
from .plan import Intent, PracticeBook, profile, uncalibrated

# Each request has a new length, position, curvature and/or pigment. Each pair
# shares path, intended width profile, pigments and state of the ground.
PATHS=[
    [(477,497),(488,500),(501,501),(514,499),(526,494)],
    [(481,505),(490,502),(501,498),(511,496),(519,495)],
    [(470,501),(483,498),(498,497),(513,499),(528,504)],
    [(475,498),(489,498),(502,498),(515,498),(529,498)],
]
CASES=[
    ('Silk',(.32,.32,.32),'dry','42468c'),
    ('Lash',(.85,.62,.29),'dry','6b2235'),
    ('Stem',(1.1,1.1,1.1),'dry','1a6953'),
    ('Stripe',(1.65,1.65,1.65),'dry','ba4427'),
    ('Ribbon',(2.25,2.25,2.25),'dry','183b70'),
    ('Lock',(3.2,2.5,1.15),'dry','cd541c'),
    ('Petal',(2.6,3.3,2.5),'dry','9b2250'),
    ('Fold',(4.6,4.6,4.6),'dry','006578'),
    ('Wing',(6.1,4.0,.9),'dry','ca3c28'),
    ('Sky',(8.2,8.2,8.2),'dry','27547b'),
    ('Whisker',(.47,.37,.24),'wet','fff5da'),
    ('Moonlight',(1.55,1.55,1.55),'wet','ffeaa6'),
    ('Gold',(3.4,3.4,3.4),'wet','ffac42'),
    ('Thread',(.78,.78,.78),'ridges','ffebe3'),
    ('Glint',(2.2,1.8,.7),'ridges','efcf63'),
    ('Braid',(5.2,5.2,5.2),'ridges','ffbf70'),
]

def evaluate(run,job):
    dest,name,side,path,ink,plan=job
    actions=plan.actions(ink,tempo=20)
    (a,initial),(b,final)=run(plan.intent.ground,actions)
    o=footprint(initial,final,path,ink)
    widths=profile(o['widths'])
    error=abs(widths-plan.intent.widths)
    stem=dest/f'{name}-{side}'
    stem.with_suffix('.paint').write_text(plan.paint(ink,tempo=20))
    Image.fromarray(final[:,:,:3].clip(0,255).astype('uint8')).save(stem.with_suffix('.png'))
    return dict(name=name,side=side,intended_path=path,ink=ink,**asdict(plan),
                observed=widths.tolist(),mae=float(error.mean()),**o,**telemetry(a,b))

def check(catalog,dest,workers=4):
    book=PracticeBook(catalog)
    dest.mkdir(parents=True,exist_ok=False)
    jobs=[]
    for i,(name,widths,ground,ink) in enumerate(CASES):
        intent=Intent(widths,ground)
        path=PATHS[i%len(PATHS)]
        for side,planner in [('before',uncalibrated),('after',book.plan)]:
            jobs.append((dest,name,side,path,ink,planner(intent,path)))
    rows=parallel(jobs,evaluate,workers)
    for a,b in zip(rows[::2],rows[1::2]):
        print(f"{a['name']:10} {a['move']['brush']:6} {a['mae']:.3f}   "
              f"{b['move']['brush']:6} {b['mae']:.3f}  #{b['source']} {np.round(b['observed'],2)}")
    errors=np.array([r['mae'] for r in rows]).reshape(-1,2)
    summary=dict(mean_mae_mm=errors.mean(axis=0).tolist(),wins=int((errors[:,0]>errors[:,1]).sum()),
                 ties=int((errors[:,0]==errors[:,1]).sum()),tests=len(errors))
    print(summary)
    if any(r['clipped'] for r in rows):raise ValueError('Enlarge observation area')
    (dest/'results.json').write_text(json.dumps(dict(summary=summary,tests=rows),indent=2,allow_nan=False))
    return rows

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('book',type=Path)
    parser.add_argument('dest',type=Path)
    parser.add_argument('-j',type=int,default=4)
    args=parser.parse_args()
    check(args.book,args.dest,args.j)
