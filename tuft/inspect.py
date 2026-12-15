"""Read the stored geometry, independently of the live solver's contact list."""
from .camera import shots
from practice.brushes import ROOT
import numpy as np
import subprocess as sp
import sys,struct
from pathlib import Path

def scan(scene):
    with sp.Popen([ROOT/'tuft-inspect'],stdin=sp.PIPE,stdout=sp.PIPE) as p:
        for i,(q,h) in enumerate(shots(scene)):
            if q[1]!=1:continue
            p.stdin.write(struct.pack('<i3f',len(h),*q[8:11]))
            p.stdin.write(h.tobytes())
            p.stdin.flush()
            raw=p.stdout.read(len(h)*24*16)
            if len(raw)!=len(h)*24*16:raise RuntimeError('Incomplete overlap read')
            yield i,q,h,np.frombuffer(raw,dtype=[('depth','f'),('other','i'),('t','f'),('u','f')]).reshape(-1,24)
        p.stdin.close()
        if p.wait():raise RuntimeError('Invalid scene geometry')
def stats(scene):
    d=[];times=[];edge=[];pairs=[]
    for i,q,h,v in scan(scene):
        a=v['depth']
        d.append(a.copy());times.append(i)
        edge.append(float(a.max()))
        u=np.unravel_index(a.argmax(),a.shape)
        pairs.append((int(u[0]),int(u[1]),int(v['other'][u]//24),int(v['other'][u]%24)))
    a=np.concatenate(d)
    k=int(np.argmax(edge))
    print(scene.name,'peak',round(edge[k],2),'frame',times[k],pairs[k],'p95,99,99.9',np.percentile(a,[95,99,99.9]).round(2),
          '>10um',round((a>10).mean()*100,3),'%','>25um',round((a>25).mean()*100,3),'%','rms',round(float(np.mean(a**2)**.5),2),
          '\npeak by link',a.max(axis=0).round(1),'\npeak over time',np.array(edge)[::12].round(1),flush=True)
if __name__=='__main__':
    for arg in sys.argv[1:]:stats(Path(arg))
