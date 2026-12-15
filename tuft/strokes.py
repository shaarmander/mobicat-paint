"""Controlled, authored gestures. No input images."""
import argparse,os,struct,subprocess as sp,time
from pathlib import Path
from practice.brushes import ROOT,RACK
import numpy as np

def score(name,packed=True,tempo=1,pressure=None,cohesion=.58,dose=1.0):
    w,head,material,n,wear=RACK[{'flat':'sky','filbert':'belly','point':'pen','blue':'round','wet':'round','dry':'round'}[name]]
    ink='ed7835'
    mode='packed' if packed else 'legacy'
    density=8
    ground=''
    load=f'dip {ink} {dose}'
    body=.47
    support='tight'
    if name=='flat':
        w=60
        mode+=' 0.15 15'
        support='rigid'
        body=.08
        load=f'dip 183e8b {dose}'
        ms=250
        p=pressure if pressure is not None else .68
        pts=[(0,490,500,0,0,30,0),(12,492.4,500,p,0,30,0),(88,507.6,500,p,0,30,0),(100,510,500,0,0,30,0)]
    elif name=='filbert':
        ms=175; density=4
        p=pressure if pressure is not None else .67
        load=f'side_dip e34725 0 ffc453 {dose}'
        pts=[(0,470,497,0,0,19,-15),(17,480,496,p*.7,-7,21,-12),(50,500,495,p,4,23,3),
             (82,520,501,.38,21,24,32),(100,530,506,0,28,24,44)]
    elif name=='point':
        ms=185;density=16
        load=f'dip 194d68 {dose}'
        pts=[(0,483,502,0,-26,21,0),(11,487,500,.47,-23,23,0),(34,494,497,.61,-12,25,12),
             (60,503,496,.45,6,23,16),(90,514,501,.31,30,24,23),(100,517,504,0,36,24,30)]
    else:
        ms=230
        p=pressure if pressure is not None else .65
        load=f'side_dip 128981 0 213978 {dose}'
        if name=='dry':load='rinse'
        if name=='wet':load=f'side_dip 128981 0 213978 {dose}'
        pts=[(0,480,500,0,0,26,-4),(12,483,500,p*.54,0,25,-4),(32,490,500,p,0,26,4),
             (63,506,500,p,0,25,23),(81,515,500,.47,0,25,28),(100,520,500,0,0,22,32)]
    out=[f'support {support} {density}','oil_solver 1000','surface3d','tuft '+mode,'lift_mm .9','prime 0 1000 .92',
         f'fibers {n}',f'tool head {w} {head} {material} {wear}',f'recipe {body} .32 1',
         f'medium .64 .12 {cohesion} .78',load,f'!{tempo}','brush 1 .24 .86 0 0 .13 1',f'gesture pull carry 100 {w} {ms}']
    return '\n'.join(out+['at '+' '.join(map(str,p)) for p in pts]+['end',''])

def capture(text,path,backend='cpu',meter=False):
    path=Path(path).resolve()
    path.parent.mkdir(parents=True,exist_ok=True)
    path.with_suffix('.paint').write_text(text)
    start=time.perf_counter()
    with path.with_suffix('.scene').open('wb') as f,path.with_suffix('.log').open('w') as log:
        f.write(struct.pack('<4sII',b'MPC6',1000,text.count('gesture ')));f.flush()
        env=dict(os.environ,MOBICAT_PROFILE=str(path.with_suffix('.height')),MOBICAT_BACKEND=backend)
        env.setdefault('OMP_NUM_THREADS','5')
        sp.run([ROOT/'tuft-paint','1000',os.devnull,'meter' if meter else 'spatial','oil'],
               env=env,stdout=f,stderr=log,input=text.encode(),cwd=ROOT,check=True)
    print(path.name,round(time.perf_counter()-start,2),'seconds',flush=True)

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('folder',type=Path)
    p.add_argument('names',nargs='+')
    p.add_argument('--backend',choices=['cpu','cuda'],default=os.environ.get('MOBICAT_BACKEND','cpu'))
    args=p.parse_args()
    for name in args.names:
        for packed in [False,True]:
            path=args.folder/(name+('-new' if packed else '-old'))
            capture(score(name,packed,tempo=20),path,args.backend)
