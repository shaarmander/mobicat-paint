"""Read physical swatch windows. Never feed a finished image to the controller."""
from contextlib import contextmanager
from concurrent.futures import ThreadPoolExecutor
import math
import subprocess
import tempfile
import numpy as np
from .brushes import ENGINE, score

MM=.25/4
THRESHOLD=.20
STATIONS=np.arange(.10,.91,.05).round(2)
def read_array(f,shape):
    n=math.prod(shape)*4
    data=f.read(n)
    if len(data)!=n: raise RuntimeError('Incomplete swatch')
    a=np.frombuffer(data,'<f4').reshape(shape)
    if not np.isfinite(a).all():raise RuntimeError('Non-finite swatch')
    return a

@contextmanager
def station():
    with tempfile.TemporaryFile() as log:
        p=subprocess.Popen([ENGINE,'1000','/dev/null','study','oil'],
                           stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=log)
        def run(ground,actions):
            rows=actions.strip().splitlines()
            if any(l.split()[:1] in (['observe'],['support'],['prime'],['oil_solver']) for l in rows):
                raise ValueError('Only submit gestures and brush service')
            lines=['observe']
            for line in rows:
                lines.append(line)
                if line.strip()=='end':lines.append('observe')
            text=score(ground,'\n'.join(lines)+'\n',study=True)
            p.stdin.write(text.encode()+b'\f')
            p.stdin.flush()
            return [(read_array(p.stdout,(6,)),read_array(p.stdout,(384,384,4))) for _ in
                    range(lines.count('observe'))]
        try:yield run
        finally:
            p.stdin.close()
            p.stdout.close()
            if p.wait():
                log.seek(0)
                raise RuntimeError(log.read().decode()[-1100:])

def parallel(jobs,fn,workers):
    """Fixed sized worker pool with a separately initialized canvas per trial."""
    def worker(chunk):
        with station() as run:
            return [(i,fn(run,item)) for i,item in chunk]
    indexed=list(enumerate(jobs))
    if workers<1:raise ValueError('Expected at least one worker')
    with ThreadPoolExecutor(max_workers=workers) as pool:
        parts=pool.map(worker,[indexed[i::workers] for i in range(min(workers,len(jobs)))])
        return [v for _,v in sorted(pair for part in parts for pair in part)]

def rgb(c):
    return np.array(list(bytes.fromhex(c)),np.float32)

def line(path,t):
    pts=np.asarray(path,float)
    arc=np.r_[0,np.linalg.norm(np.diff(pts,axis=0),axis=1).cumsum()]
    return np.array([np.interp(t,arc/arc[-1],a) for a in pts.T]).T

def footprint(before,after,path,ink,other=None):
    """Visible transverse envelope at 17 stations. Three slices per station.

    Depth may decrease under an opaque stroke through a yielding film. Measure
    the rendered material color change relative to the clean ground instead.
    """
    c=before[:,:,:3]
    dist=np.linalg.norm(after[:,:,:3]-c,axis=2)
    scale=np.linalg.norm(c-rgb(ink),axis=2)
    if other:scale=np.minimum(scale,np.linalg.norm(c-rgb(other),axis=2))
    ratio=dist/np.maximum(scale,22.)
    pts=line(path,STATIONS)
    v=line(path,STATIONS+.025)-line(path,STATIONS-.025)
    v/=np.linalg.norm(v,axis=1,keepdims=True)
    normal=np.column_stack((-v[:,1],v[:,0]))
    # Supersample the transverse direction to reduce quantization of the threshold.
    r=np.arange(-181,181.5,.5)
    coords=((pts[:,None,None,:]-[452,452])*4-.5+
            normal[:,None,None,:]*r[None,None,:,None]+
            v[:,None,None,:]*np.arange(-1,2)[None,:,None,None])
    x,y=coords.transpose(3,0,1,2)
    valid=(x>=0)&(x<383)&(y>=0)&(y<383)
    x=x.clip(0,382.999);y=y.clip(0,382.999)
    i,j=x.astype(int),y.astype(int)
    a,b=x-i,y-j
    val=((1-b)*((1-a)*ratio[j,i]+a*ratio[j,i+1])+
         b*((1-a)*ratio[j+1,i]+a*ratio[j+1,i+1]))*valid
    marked=val>=THRESHOLD
    any_paint=marked.any(axis=2)
    left=r[marked.argmax(axis=2)]
    right=r[-1-marked[:,:,::-1].argmax(axis=2)]
    span=np.where(any_paint,right-left+.5,0)
    center=np.where(any_paint,(left+right)/2,0)
    fill=.5*marked.sum()/max(span.sum(),1)
    edge=np.maximum(left<=r[0],right>=r[-1])&any_paint
    return dict(widths=(np.median(span,axis=1)*MM).tolist(),
                centers=(np.median(center,axis=1)*MM).tolist(),
                fill=float(fill), clipped=bool(edge.any()),
                continuity=float(any_paint.mean()),
                relief_mm=float(np.quantile((after[:,:,3]-before[:,:,3])[ratio>=THRESHOLD],.9))
                if np.max(ratio)>=THRESHOLD else 0.)

def telemetry(old,new):
    spent,picked,_,packets,contacts,_=new-old
    return dict(deposit_nl=float(spent)*2.1875,pickup_nl=float(picked)*2.1875,
                remaining_nl=float(new[2])*2.1875,packets=int(packets),contacts=int(contacts))
