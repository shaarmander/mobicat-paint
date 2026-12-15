"""Measure the actual deposited oil independently of camera light and texture."""
import numpy as np
from pathlib import Path

def depth(path):
    with Path(path).with_suffix('.height').open('rb') as f:
        d=int(np.fromfile(f,'<i4',count=1)[0])
        p=np.fromfile(f,dtype=[('x','<i4'),('y','<i4'),('h','<f4')])
    return d,p

def cross(path):
    d,p=depth(path)
    n=d*4
    x,y,h=p['x'],p['y'],p['h']
    # Each section is normal to travel, across the central 10 mm of a flat.
    rows=[]
    for z in np.linspace(-.5,.5,9):
        keep=(x==round(500*d+z*n))
        film=np.zeros(32*n)
        idx=y[keep]-500*d+16*n
        inside=(idx>=0)&(idx<len(film))
        film[idx[inside]]=h[keep][inside]
        window=film[n*11:n*21]
        rz=np.mean(np.ptp(window.reshape(5,-1),axis=1))
        visible=np.where(film>5)[0]
        width=float(visible[-1]-visible[0]+1)/n if len(visible) else 0
        rows.append(dict(width=width,relief=float(rz),mean=float(window.mean()),
                         cover=float((window>5).mean())))
    return {k:float(np.mean([row[k] for row in rows])) for k in rows[0]}

if __name__=='__main__':
    import sys
    for p in sys.argv[1:]:print(p,cross(p))
