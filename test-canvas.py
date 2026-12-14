"""Post-transfer clearance, prescribed pose, tension and recovery tests."""
from pathlib import Path
import sys, tempfile, subprocess
from canvas import capture, frames
import numpy as np
def sample(grid,x,y):
    x=np.clip(x,0,len(grid)-1.000001)
    y=np.clip(y,0,len(grid)-1.000001)
    a,b=x.astype(int),y.astype(int)
    u,v=x-a,y-b
    return np.where(u+v<=1,
                    (1-u-v)*grid[b,a]+u*grid[b,a+1]+v*grid[b+1,a],
                    (u+v-1)*grid[b+1,a+1]+(1-v)*grid[b,a+1]+(1-u)*grid[b+1,a])
def audit(path):
    fails=count=0
    peak=-1000
    t=np.arange(24*8+1)/8
    link=np.minimum(t.astype(int),23)
    for i,(h,b,z,g) in enumerate(frames(path)):
        if not len(b):continue
        pts=b[:,:75].astype(float).reshape(-1,25,3)
        radius=b[:,79:80]+(b[:,80:81]-b[:,79:80])*t/24
        x,y,zp=(pts[:,link]+np.diff(pts,axis=1)[:,link]*(t-link)[None,:,None]).transpose(2,0,1)
        scale=len(g)//1000
        gap=sample(g,x*scale,y*scale)+sample(z,x/10,y/10)+radius-zp
        count+=gap.size
        fails+=np.count_nonzero(gap>1.e-4)
        peak=max(peak,gap.max())
    print(path,count,fails,peak)
    assert count and not fails and np.isfinite(peak)

def check(folder,name,support,y=499,pressure=1,density=4):
    path=folder/(name+'.scene')
    score=Path('Canvas.paint').read_text().replace(' 499 ',f' {y} ').replace('!5\n','!1\n').replace('wait_ms 1600','wait_ms 4500')
    if pressure!=1:
        src=[]
        for row in score.splitlines():
            v=row.split()
            if v and v[0]=='at':
                v[4]=str(float(v[4])*pressure)
                row=' '.join(v)
            src.append(row)
        score='\n'.join(src)
    capture(score,path,support,density)
    depth=[]
    motion=[]
    contacts=[]
    for h,b,z,g in frames(path):
        assert np.isfinite(z).all()
        assert not np.any(z[[0,-1],:]) and not np.any(z[:,[0,-1]])
        depth.append(-z.min())
        if len(b):
            motion.append(h[5:14])
            contacts.append(h[2])
            pts=b[:,:75].reshape(-1,25,3)
            lengths=np.linalg.norm(np.diff(pts,axis=1),axis=2)
            assert np.allclose(lengths,lengths[:,:1],atol=.00015)
    audit(path)
    assert abs(depth[-1])<.02
    assert max(contacts)>0
    print(name, 'max deflection',max(depth),'final',depth[-1])
    return max(depth),np.asarray(motion),np.asarray(contacts)

if __name__=='__main__':
    if len(sys.argv)>1:
        for path in sys.argv[1:]:
            audit(path)
    else:
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            r,rm,rc=check(root,'rigid','rigid')
            t,tm,tc=check(root,'tight','tight')
            l,lm,lc=check(root,'loose','loose')
            edge,_,_=check(root,'edge','loose',y=12)
            light,_,_=check(root,'light','loose',pressure=.55)
            fine,fm,_=check(root,'fine','loose',density=8)
            assert r==0<t<l and 0<edge<l and 0<light<l
            assert all(np.array_equal(rm,m) for m in (tm,lm,fm))
            assert rc.sum()>tc.sum()>lc.sum()
            assert abs(fine-l)<.03*l
            cam=root/'lens'
            cam.write_text('20 485 500 10 0 75 140\n')
            rgb=subprocess.check_output(['./canvas-view',root/'loose.scene',cam,'256','508'])
            assert len(rgb)==256*256*3 and len(set(rgb))>100
            print('Canvas regression checks passed')
