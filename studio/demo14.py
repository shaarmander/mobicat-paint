"""Capture only actual solver frames, plus free-air travel after separation."""
import ctypes as ct
import sys
import json
import time
from pathlib import Path

import numpy as np
from PIL import Image
from .oil import P, Mark, Board, spectrum
from .demo13 import lens, prime

lens.macro14.argtypes=lens.macro13.argtypes[:-1]+[ct.c_int,P]
lens.macro14.restype=None


def view(b,cells,hairs,m,mm,angle,centre=(5600,5520),size=(720,1280),direction=-1):
    w,h=size
    rgb=np.empty((h,w,3),'u1')
    roots,_=b.rack(m)
    assert cells.flags.c_contiguous and cells.dtype==np.float32 and cells.shape==(b.side,b.side,44)
    count=0 if hairs is None else len(hairs)
    if count:
        assert hairs.shape==(len(roots),60) and hairs.flags.c_contiguous
    lens.macro14(cells.ctypes.data,hairs.ctypes.data if count else None,roots.ctypes.data,
                 b.side,count,b.pitch*250,w,h,*centre,mm*1000,angle,direction,2 if m.tool=='knife' else 1,rgb.ctypes.data)
    return Image.fromarray(rgb)


def capture(folder,name,b,m,mm,angle,centre=(5600,5520),count=92,direction=-1):
    out=folder/name
    out.mkdir(parents=True,exist_ok=True)
    start=time.monotonic()
    before=b.volume()
    frames=[]
    def grab(cells,hair,index):
        im=view(b,cells,hair,m,mm,angle,centre,direction=direction)
        im.save(out/f'{index:03d}.jpg',quality=95,subsampling=0)
    def sample(f):
        a=f.fibres
        grab(f.cells,a,f.index)
        frames.append([f.phase,float(a[:,10].sum()),float(abs(a[:,58]).max()),float(a[:,56].max()),
                       int((a[:,27]>0).sum()),float(f.cells[:,:,31].max())])
        if f.index==count-1:
            for j in range(1,10):
                air=a.copy()
                air[:,22]+=600*j
                air[:,21]+=(5 if name!="lantern" else 5+j*4)*j
                grab(f.cells,air,f.index+j)
    v=b.mark(m,samples=count,capture=sample)
    net=b.volume()-before
    assert abs(net-v.ink+v.pickup)<2e-4
    info=dict(name=name,tool=m.tool,frame_count=len(frames)+9,steps=v.steps,active_bricks=v.active_bricks,
              net_ul=net,picked_ul=v.pickup,laid_ul=v.ink,balance_ul=net-v.ink+v.pickup,
              peak_um=float(b.depth.max()),min_um=float(b.depth.min()),hairs=len(v.fibres),
              simulation_s=v.seconds,wall_s=time.monotonic()-start)
    print(info,flush=True)
    (out/'stats.json').write_text(json.dumps(info,indent=2))
    np.savetxt(out/'samples.csv',frames,delimiter=',',header='phase,bridge_equiv_um,twist_rad,throat_um,contacts,bow_um')
    np.save(out/'height.npy',b.depth)
    return v


def controls(folder):
    with Board(448,solver='studio') as b:
        prime(b,'184366',62)
        m=Mark([(35,20,9),(28,23,10),(19,20,10),(8,23,9)],'ffb644','round',
               load=116,pressure=1.52,pickup=.47,speed=52)
        capture(folder,'gold',b,m,3.74,43,count=100)
    with Board(448,solver='studio') as b:
        prime(b,'306989',100)
        m=Mark([(36,22,10),(8,22,10)],'effaff','round',load=0,pickup=0,pressure=1.32,speed=72)
        capture(folder,'furrow',b,m,3.43,39,count=88)
    with Board(448,solver='studio') as b:
        prime(b,'2a3346',15)
        first=Mark([(28,11,10),(27,33,10)],'e03d1c','round',pressure=1.64,load=167,speed=31)
        b.mark(first)
        m=Mark([(37,22,11),(8,22,11)],'fff8e0','round',load=0,pressure=1.49,pickup=.99,speed=31)
        capture(folder,'pull',b,m,4.02,48,count=99)
    with Board(448,solver='studio') as b:
        prime(b,'194c53',16)
        for k,col in [(18,'db401a'),(22,'fa8516'),(26,'ffcc63')]:
            b.mark(Mark([(35,k,8),(10,k,8)],col,'round',load=123,pressure=1.25,speed=41))
        m=Mark([(36,22,11),(10,22,11)],'ffffff','knife',pressure=1.53,pickup=.92,load=0,speed=48)
        capture(folder,'steel',b,m,4.62,56,count=86)
    with Board(448,solver='studio') as b:
        prime(b,'602423',36)
        m=Mark([(30,22,7),(21,22,7)],'ffdf92','round',load=122,pressure=1.08,pickup=.2,speed=31)
        capture(folder,'lift',b,m,1.52,20,centre=(5470,5520),count=140)


if __name__=='__main__':
    controls(Path(sys.argv[1]))
