"""Film the physical brush, using identical timing and lenses within each pair."""
import argparse
import json
import os
from pathlib import Path
import struct
import subprocess as sp
from concurrent.futures import ThreadPoolExecutor
import numpy as np
from .brushes import ROOT, ENGINE, Move, score
from .measure import line

PAIRS=['Ribbon','Lock','Braid','Wing']
FPS=24
W=864
def ease(t):
    t=min(1,max(0,t))
    return t*t*(3-2*t)

def capture(cmd,scene):
    with scene.open('wb') as out, scene.with_suffix('.log').open('w') as log:
        out.write(struct.pack('<4sII',b'MPC6',1000,cmd.count('gesture ')))
        out.flush()
        sp.run([ENGINE,'1000',os.devnull,'spatial','oil'],input=cmd.encode(),
               stdout=out,stderr=log,check=True)

def poses(scene):
    # Find the active frames without copying the 4000-square relief field.
    with scene.open('rb') as f:
        f.seek(12)
        while raw:=f.read(60):
            pose=np.frombuffer(raw,'<f4')
            f.seek(324*int(pose[3])+40804+32+4000,1)
            d,n=struct.unpack('<ii',f.read(8))
            f.seek(n*5124,1)
            _,_,w,h=struct.unpack('<4i',f.read(16))
            f.seek(w*h*4+48,1)
            n=struct.unpack('<i',f.read(4))[0]
            f.seek(n*32,1)
            yield pose

def camera(scene,name,path):
    h=np.array(list(poses(scene)))
    on=np.flatnonzero(h[:,1]==1)
    first,last=on[0],on[-1]
    # Same center, focus, camera angle & speed on both sides.
    macro=name=='Split'
    big=name in ('Braid','Wing')
    track=[]
    for i in range(106 if macro else 92):
        t=min(1,i/(96 if macro else 73))
        f=.52*t+.48*ease(t)
        point=line(path,[f])[0]
        blend=ease((t-.34)/.65)
        span0={'Split':22,'Ribbon':28,'Lock':38,'Braid':58,'Wing':55}[name]
        span1={'Split':70,'Ribbon':68,'Lock':57,'Braid':76,'Wing':81}[name]
        x,y=point*(1-blend)+np.array([500,500])*blend
        y-=1.7*(1-blend)
        az=(-20+25*f)*(1-blend)
        tilt=53-(25 if big else 38)*blend
        span=span0*(1-blend)+span1*blend
        k=round(first+(last-first)*t) if t<1 else last+1
        track.append(f'{k} {x:.4f} {y:.4f} 0 {az:.4f} {tilt:.4f} {span:.4f}')
    return track

def render(scene,track,width=W):
    view=scene.with_suffix('.cam')
    view.write_text('\n'.join(track)+'\n')
    with sp.Popen([ROOT/'canvas-view',scene,view,str(width)],stdout=sp.PIPE) as p:
        try:
            sp.run(['ffmpeg','-v','error','-y','-nostdin','-f','rawvideo','-r','24','-s',
                    f'{width}x{width}','-pix_fmt','rgb24','-i','-','-c:v','libx264',
                    '-threads','2','-crf','13','-preset','veryfast','-pix_fmt','yuv420p',
                    scene.with_suffix('.mp4')],stdin=p.stdout,check=True)
        finally:
            p.stdout.close()
        if p.wait():raise RuntimeError('Inspector failed')

def take(job):
    name,cmd,path,scene=job
    print('Start',scene.stem,flush=True)
    scene.with_suffix('.paint').write_text(cmd)
    capture(cmd,scene)
    track=camera(scene,name,path)
    render(scene,track)
    scene.unlink()
    print('Finished',scene.stem,flush=True)

def make(source,dest):
    dest.mkdir(exist_ok=False)
    os.environ.setdefault('OMP_NUM_THREADS','3')
    tests=json.loads((source/'results.json').read_text())['tests']
    path=[(477,505),(489,499),(502,497),(514,498),(523,496)]
    split=Move('edge',pressure=.68,roll=20,turn=-39,speed=51)
    jobs=[('Split',score('dry',split.gesture(path,'cb3e32','f6a128',tempo=20)),
           path,dest/'Split.scene')]
    for row in tests:
        if row['name'] in PAIRS:
            stem=row['name']+'-'+row['side']
            jobs.append((row['name'],(source/(stem+'.paint')).read_text(),
                         row['intended_path'],dest/(stem+'.scene')))
    with ThreadPoolExecutor(2) as pool:
        list(pool.map(take,jobs))

if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('source',type=Path)
    cli.add_argument('dest',type=Path)
    args=cli.parse_args()
    make(args.source,args.dest)
