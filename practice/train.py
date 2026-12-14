"""Build a catalog of actual marks on independent canvas coupons."""
import argparse
from dataclasses import asdict, replace
import json
from pathlib import Path
from time import monotonic
import numpy as np
from PIL import Image
from .brushes import Move, RACK, INK, fingerprint
from .measure import parallel, footprint, telemetry, rgb, THRESHOLD

def drills():
    for name in reversed(RACK):
        m=Move(name)
        sweep=[replace(m,pressure=p) for p in (.22,.35,.48,.60,.73,.88,.98)]
        roll=[replace(m,roll=r) for r in (28,48,60,72,84,-56)]
        speed=[replace(m,speed=s) for s in (37,114)]
        lean=[replace(m,tilt=t) for t in (8,36,49)]
        cuts=[replace(m,profile='point',pressure=p,turn=r) for p,r in
              [(.45,0),(.71,0),(.94,0),(.85,46),(.85,79),(.62,-55)]]
        leaves=[replace(m,profile='leaf',pressure=.95,roll=r,turn=-r) for r in (0,60)]
        if name in ('sky','belly','haze','soft'):
            cuts=cuts[1::2]
            lean=lean[1:2]
        for movement in sweep+roll+speed+lean+cuts+leaves+[replace(m,profile='chisel',pressure=.51)]:
            yield 'dry',movement,'single'
        for ground in ('wet','ridges'):
            for movement in [sweep[1],m,roll[2],*cuts[1::2],leaves[0]]:
                yield ground,movement,'single'
        yield 'dry',replace(m,dose=.05),'depletion'
        yield 'dry',m,'split'

def trial(run,job):
    index,(ground,m,kind),dest=job
    ink=INK[ground]
    other='ce422d' if kind=='split' else None
    ys=(482,500,518) if kind=='depletion' and RACK[m.brush][0]<=15.6 else (500,)
    if kind=='depletion' and len(ys)==1:
        # For oversized tools repeat in place. Distinct from separated pulls.
        ys=(500,500,500)
    paths=[[(476,y),(524,y)] for y in ys]
    cmd=''.join(m.gesture(path,ink,other,service=(i==0)) for i,path in enumerate(paths))
    samples=run(ground,cmd)
    traces=[]
    for i,path in enumerate(paths):
        old,before=samples[i]
        new,after=samples[i+1]
        traces.append({**footprint(before,after,path,ink,other),**telemetry(old,new)})
    name=f'{index:04}.png'
    photo=Image.fromarray(after[:,:,:3].clip(0,255).astype('uint8'))
    photo.save(dest/'swatches'/name)
    return dict(id=index,ground=ground,move=asdict(m),kind=kind,image='swatches/'+name,
                ink=ink,second=other,rows=list(ys),observations=traces)

def short_trial(run,job):
    # The arm lags the requested XY; bristle drag shifts it again. Observe
    # visible endpoints rather than inferring them from the handle pose.
    name,mode,p,length=job
    move=Move(name,pressure=p,profile=mode)
    ink=INK["dry"]
    path=[(490,500),(490+length,500)]
    (a,u),(b,v)=run("dry",move.gesture(path,ink))
    value=np.linalg.norm((u-v)[:,:,:3],axis=2)
    scale=np.linalg.norm(u[:,:,:3]-rgb(ink),axis=2)
    x=np.flatnonzero((value>THRESHOLD*scale).any(axis=0))
    if not len(x):return None
    return dict(move=asdict(move),length=length,
                start=(float(x.min())+.5)/4-38,
                end=(float(x.max())+.5)/4-38-length)

def short_drills(workers):
    jobs=[(n,mode,p,d) for n in ('tip','round','pen')
          for mode,p in [('even',.73),('even',.98),('point',.71),('chisel',.51)]
          for d in (6,12,18,26)]
    return [r for r in parallel(jobs,short_trial,workers) if r]

def train(dest,workers=4):
    dest.mkdir(parents=True,exist_ok=False)
    (dest/'swatches').mkdir()
    jobs=[(i,v,dest) for i,v in enumerate(drills())]
    start=monotonic()
    print(len(jobs),'independent exercises',flush=True)
    rows=parallel(jobs,trial,workers)
    catalog=dict(version=1,profile=fingerprint(),units='mm',length_mm=12,swatches=rows,short=short_drills(workers))
    (dest/'catalog.json').write_text(json.dumps(catalog,indent=2,allow_nan=False))
    print(len(rows),'recorded in',round(monotonic()-start,1),'s')

if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('dest',type=Path)
    cli.add_argument('-j',type=int,default=4)
    args=cli.parse_args()
    train(args.dest,args.j)
