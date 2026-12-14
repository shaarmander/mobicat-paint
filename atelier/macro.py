"""Re-run two committed gestures with denser camera sampling for the close-ups."""
import argparse
import os
from pathlib import Path
import numpy as np
from practice.takes import capture, poses, render, ease

def detail(folder,index,center):
    score=(folder/'oil.paint').read_text().splitlines(keepends=True)
    k=next(i for n,i in enumerate((i for i,s in enumerate(score) if s.startswith('gesture ')),1) if n==index)
    last=score.index('end\n',k)
    tempo=max(i for i in range(k) if score[i].startswith('!'))
    # The exclamation mark controls the film clock only.
    score[tempo]='!30\n'
    scene=folder/'macro.scene'
    capture(''.join(score[:last+1]),scene)
    h=np.array(list(poses(scene)))
    active=np.flatnonzero((h[:,0]==index)&(h[:,1]==1))
    first,final=active[0],active[-1]
    stops=[]
    for i in range(96):
        t=i/95
        fraction=min(1,i/84)
        k=round(first+(final-first)*fraction) if i<=84 else final+1
        x,y=h[min(k,final),5:7]
        f=ease((t-.3)/.70)
        x=x*(1-f)+center[0]*f
        y=(y-2.3)*(1-f)+center[1]*f
        span=27+38*f
        stops.append(f'{k} {x:.4f} {y:.4f} 0 {-14+19*t:.3f} {54-32*f:.3f} {span:.4f}')
    render(scene,stops)
    scene.unlink()

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('folder',type=Path)
    r=p.parse_args().folder
    os.environ.setdefault('OMP_NUM_THREADS','4')
    detail(r/'tide',17,(506,531))
    detail(r/'amber',103,(460,490))
