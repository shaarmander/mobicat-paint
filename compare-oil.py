"""Check a 3E capsule union above the film against its nominal inventory.

Only the local fluid is included. No subtraction for bristle occlusion.
The MPC6 mesh integral is available separately via canvas-view ... audit.
"""
import sys
from pathlib import Path
import numpy as np
import runpy
from canvas import frames
sample=runpy.run_path(str(Path(__file__).with_name('test-canvas.py')))['sample']

def measure(threads,g,z,step):
    # Sparse XY groups. Rasterize the union in each 16x16x16 voxel block
    # at cell centers. Only visit blocks near capsule bounding boxes.
    cells={}
    for row in threads.astype(float):
        a,b,r=row[:3],row[3:6],row[9]
        if r<=0:continue
        lo=np.floor((np.minimum(a,b)-r)/(16*step)).astype(int)
        hi=np.floor((np.maximum(a,b)+r)/(16*step)).astype(int)
        for ijk in np.ndindex(tuple(hi-lo+1)):
            cells.setdefault(tuple(ijk+lo),[]).append((a,b,r))
    count=0
    u=(np.arange(16)+.5)*step
    for key,group in cells.items():
        x0,y0,z0=np.array(key)*16*step
        x,y,w=x0+u[:,None,None],y0+u[None,:,None],z0+u[None,None,:]
        h=sample(g,4*x,4*y)+sample(z,x/10,y/10)
        if w.max()<=h.min():continue
        inside=np.zeros((16,16,16),bool)
        for a,b,r in group:
            d=b-a
            X,Y,Z=x-a[0],y-a[1],w-a[2]
            t=np.clip((X*d[0]+Y*d[1]+Z*d[2])/max(1e-20,d@d),0,1)
            inside|=(X-d[0]*t)**2+(Y-d[1]*t)**2+(Z-d[2]*t)**2<=r*r
        count+=np.count_nonzero(inside&(w>h))
    return 15.625*count*step**3

if __name__=='__main__':
    path=sys.argv[1]
    wanted=set(map(int,sys.argv[2:]))
    print('frame,inventory_nL,union_5um_nL,union_2_5um_nL,ratio')
    for i,(_,_,z,g,_,p) in enumerate(frames(path,True,True)):
        if i not in wanted:continue
        assert p.shape[1]==10 and len(p)>0
        length=np.linalg.norm(p[:,:3]-p[:,3:6],axis=1)
        target=15.625*np.pi*(np.maximum(.04,length)*p[:,9]**2).sum()
        coarse=measure(p,g,z,.02)
        fine=measure(p,g,z,.01)
        print(f'{i},{target:.8f},{coarse:.8f},{fine:.8f},{fine/target:.6f}',flush=True)
