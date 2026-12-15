"""Read the recorded rods, including real base and tip radii, at each exposure."""
from pathlib import Path
import struct,os
import numpy as np
from practice.takes import render,ease

def shots(scene):
    with Path(scene).open('rb') as f:
        if f.read(4)!=b'MPC6':raise ValueError('Expected MPC6')
        f.seek(12)
        while raw:=f.read(60):
            pose=np.frombuffer(raw,'<f4')
            hairs=np.frombuffer(f.read(324*int(pose[3])),'<f4').reshape(-1,81)
            f.seek(40804+32+4000,1)
            _,n=struct.unpack('<ii',f.read(8))
            f.seek(n*5124,1)
            _,_,w,h=struct.unpack('<4i',f.read(16))
            f.seek(w*h*4+48,1)
            n=struct.unpack('<i',f.read(4))[0]
            f.seek(n*32,1)
            yield pose,hairs

def section(scene):
    p,h=next((p,h) for p,h in shots(scene) if p[1]==1)
    a=p[8:11]
    u=np.array([a[1],-a[0],0])
    u/=np.linalg.norm(u)
    x=u*p[11]+np.array([u[1],-u[0],0])*p[12]
    if not Path(scene).stem.endswith('-old'):
        x-=a*np.dot(a,x)
        x/=np.linalg.norm(x)
        y=np.cross(a,x)
    else:y=np.array([x[1],-x[0],0])
    return np.column_stack(((h[:,:3]-p[5:8])@x,(h[:,:3]-p[5:8])@y,h[:,-2]))*.25

def overlaps(roots):
    # Sweep x, using the measured diameter of each filament.
    v=roots[roots[:,0].argsort()]
    maxr=v[:,2].max()
    total=0
    for i,(x,y,r) in enumerate(v):
        cand=v[i+1:np.searchsorted(v[:,0],x+r+maxr,side='right')]
        total+=int(np.sum(np.hypot(cand[:,0]-x,cand[:,1]-y)<cand[:,2]+r))
    return total

def trace(scene):
    rows=[]
    for i,(p,h) in enumerate(shots(scene)):
        if p[1]!=1:continue
        tips=h[:,72:75]
        z=np.quantile(tips[:,2],.24)
        focus=np.median(tips[tips[:,2]<=z,:2],axis=0)
        rows.append([i,*focus,p[2],np.ptp(tips[:,1])*.25])
    return np.array(rows)

def wide_angle(scene):
    v=trace(scene)
    lines=[]
    for i in range(108):
        t=i/107
        k=round(t*(len(v)-1))
        idx,x,y=v[k,:3]
        span=153-46*ease(t)
        lines.append(f'{int(idx)} {x+13} {y} {37-17*ease(t)} {-27+41*t} {53-8*t} {span}')
    return lines

def camera(scene,name):
    if name=='wide':return wide_angle(scene)
    v=trace(scene)
    frames={'filbert':155,'point':133,'flat':136,'blue':135,'wet':126}[name]
    wide,close,final,cy={'filbert':(58,29,90,500),'blue':(26,17,47,500),
        'point':(11,6.5,39,499),'flat':(79,58,78,500),'wet':(15,8,14,500)}[name]
    mid=v[:,1:3].copy()
    for axis in range(2):
        mid[:,axis]=np.convolve(np.pad(mid[:,axis],6,mode='edge'),np.ones(13)/13,'valid')
    lines=[]
    for i in range(frames):
        t=i/(frames-1)
        f=min(1,t/.88)
        k=round(f*(len(v)-1))
        a=ease(f/.47)
        b=ease((t-.50)/.49) if name!='wet' else 0
        x,y=mid[k]
        span=(wide+(close-wide)*a)*(1-b)+final*b
        x=(x-span*(.04+.10*a))*(1-b)+500*b
        y=(y-.034*span)*(1-b)+cy*b
        az=(-22+40*f)*(1-b)
        tilt=(50+10*a)*(1-b)+9*b
        shot=int(v[k,0])+(f>=1)
        if name=='wet':
            shot=int(v[round((.10+.68*f)*(len(v)-1)),0])
            x,y=mid[shot-int(v[0,0])]
            az=32-62*t
            tilt=63
        lines.append(f'{shot} {x:.4f} {y:.4f} 0 {az:.4f} {tilt:.4f} {span:.4f}')
    return lines

if __name__=='__main__':
    import sys
    os.environ.setdefault('OMP_NUM_THREADS','5')
    folder=Path(sys.argv[1])
    for stem in sys.argv[2:]:
        scene=folder/(stem+'.scene')
        if stem=='wide-new' and not scene.exists():
            scene.symlink_to('filbert-new.scene')
        print(stem,overlaps(section(scene)),flush=True)
        if stem.endswith('-new'):os.environ['MOBICAT_PACKED_VIEW']='1'
        else:os.environ.pop('MOBICAT_PACKED_VIEW',None)
        render(scene,camera(scene,stem.split('-')[0]))
