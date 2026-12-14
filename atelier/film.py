"""Render the committed spatial records through the 3D inspection camera."""
import json
import argparse
from pathlib import Path
import subprocess as sp
import os
import numpy as np
from practice.takes import ROOT, W, poses, ease, render


def path(scene, cat):
    h=np.array(list(poses(scene)))
    selected=[]
    for i in range(1,int(h[-1,0])+1):
        active=np.flatnonzero((h[:,0]==i)&(h[:,1]==1))
        if not len(active):raise RuntimeError(f'No pose for gesture {i}')
        # Always take a loaded contact. Include lifts in the slower passages.
        slow=(i<10 or 92<=i<=117 or 137<=i<=147) if cat else (i<=17 or 55<=i<=60)
        n=min(5 if slow else 2,len(active))
        selected.extend(active[np.linspace(.15*(len(active)-1),.94*(len(active)-1),n).round().astype(int)])
        up=np.flatnonzero((h[:,0]==i)&(h[:,1]==2))
        up=up[up>active[-1]]
        if len(up) and (slow or cat or i%2==0):selected.append(up[len(up)//2])
    selected.extend([len(h)-1]*32)
    end=h[-1,0]
    # Keyframes in board coordinates, with a close look at the eye and nose.
    keys=([(1,120,134,-12,24,191),(24,128,127,-5,9,231),(51,125,117,6,10,218),
           (80,117,100,9,13,184),(98,114,115,-8,23,110),(117,116,119,-12,31,110),
           (141,125,125,2,12,153),(169,124,127,9,11,204),
           (end,127.8,127.8,0,0,255.4)] if cat else
          [(1,78,78,-12,20,123),(19,84,88,0,6,155),(45,87,85,6,10,143),
           (60,65,87,1,24,108),(83,78,88,-4,12,143),(end,84,84,0,0,167.5)])
    track=[]
    start=[next(j for j,k in enumerate(selected) if h[k,0]>=x[0]) for x in keys]
    start[-1]=len(selected)-17
    previous=-1
    meta=[]
    for j,k in enumerate(selected):
        assert k>=previous
        previous=k
        a=min(len(keys)-2,np.searchsorted(start,j,side='right')-1)
        f=ease((j-start[a])/(start[a+1]-start[a]))
        u,v=np.array(keys[a][1:]),np.array(keys[a+1][1:])
        x,y,az,tilt,span=u+f*(v-u)
        offset=372 if cat else 416
        track.append(f'{k} {offset+x:.4f} {offset+y:.4f} 0 {az:.4f} {tilt:.4f} {span:.4f}')
        meta.append([int(k),int(h[k,0]),int(h[k,1])])
    scene.with_suffix('.json').write_text(json.dumps(meta))
    return track,len(h)-1


def shoot(folder,dest,cat=False):
    os.environ.setdefault('OMP_NUM_THREADS','5')
    scene=folder/'oil.scene'
    track,last=path(scene,cat)
    print(folder,len(track),'frames',flush=True)
    dest.mkdir(exist_ok=True,parents=True)
    still=folder/'still.cam'
    still.write_text(f'{last} 500 500 0 0 0 {255.5 if cat else 167.5}\n')
    with sp.Popen([ROOT/'canvas-view',scene,still,'2016'],stdout=sp.PIPE) as proc:
        sp.run(['ffmpeg','-v','error','-y','-nostdin','-f','rawvideo','-s','2016x2016',
                '-pix_fmt','rgb24','-i','-','-vf','scale=1440:1440:flags=lanczos',
                '-frames:v','1',dest/('Amber-Hour.png' if cat else 'Low-Tide.png')],
               stdin=proc.stdout,check=True)
        if proc.wait():raise RuntimeError('Still failed')
    render(scene,track,W)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('root',type=Path)
    p.add_argument('dest',type=Path)
    p.add_argument('which',choices=['tide','amber','both'],default='both',nargs='?')
    args=p.parse_args()
    for name in ('tide','amber'):
        if args.which in ('both',name):shoot(args.root/name,args.dest,name=='amber')
