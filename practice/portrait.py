"""Photograph a completed practice.nap scene from the physical replay."""
import argparse
import json
from pathlib import Path
import os
import numpy as np
import subprocess as sp
from .takes import render, poses, ease, ROOT

def shoot(folder):
    os.environ.setdefault("OMP_NUM_THREADS","5")
    scene=folder/'Nap.scene'
    h=np.array(list(poses(scene)))
    sequence=[0]
    for j in range(1,int(h[-1,0])+1):
        active=np.flatnonzero((h[:,0]==j)&(h[:,1]==1))
        if not len(active):raise ValueError('Missing stroke '+str(j))
        if j>1:
            travel=np.flatnonzero((h[:,0]==j)&(h[:,1]==2))
            if len(travel):sequence.append(travel[len(travel)//2])
        sequence.extend(active)
    sequence.extend([len(h)-1]*40)
    track=[]
    for i,n in enumerate(sequence):
        u=i/len(sequence)
        close=ease((u-.59)/.07)*(1-ease((u-.765)/.105))
        t=ease((u-.85)/.15)
        x=500-26*close
        y=500+3*close
        angle=(25-10*u+10*close)*(1-t)
        az=(-13+22*u)*(1-t)
        span=203-18*u-71*close-5*t
        track.append(f'{n} {x:.5f} {y:.5f} 0 {az:.5f} {angle:.5f} {span:.5f}')
    (folder/'contact.json').write_text(json.dumps(h[sequence,2].astype(int).tolist()))
    render(scene,track)
    with sp.Popen([ROOT/'canvas-view',scene,folder/'still.cam','1728'],stdout=sp.PIPE) as p:
        sp.run(['ffmpeg','-v','error','-y','-nostdin','-f','rawvideo','-s','1728x1728','-pix_fmt',
                'rgb24','-i','-','-vf','scale=1080:1080:flags=lanczos','-frames:v','1',
                folder/'Sunbeam.png'],stdin=p.stdout,check=True)
        if p.wait():raise RuntimeError('Still rendering failed')

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('folder',type=Path)
    shoot(parser.parse_args().folder)
