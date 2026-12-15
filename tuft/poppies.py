"""A small, authored alla prima study. Each petal is a sweep of a loaded filbert."""
from pathlib import Path
import os
import numpy as np
from practice.brushes import Move
from practice.takes import render,ease,poses
from .strokes import capture

def study():
    score=['support tight 4\noil_solver 1000\nsurface3d\ntuft packed\nlift_mm 1.6\nprime 0 1000 .93\n'
           'coat 387 387 613 613 123844 .56 .78 1 .08\nrecipe .61 .38 1\nmedium .68 .07 .52 .82\n']
    def stroke(brush,pigments,pts,press=.82,roll=-14,turn=24,profile='even'):
        m=Move(brush,press,tilt=24,roll=roll,turn=turn,speed=90,dose=1.75,profile=profile)
        score.append(m.gesture(np.asarray(pts)+430,*pigments.split(),tempo=2.4))
    for p in [[(68,148),(63,119),(55,85),(51,55)],[(88,147),(85,126),(95,100),(105,84)],
              [(46,149),(38,126),(27,113),(22,100)]]:
        stroke('tip','73af89 ebd779',p,.74)
    for p in [[(60,113),(51,101),(37,97)],[(59,108),(68,97),(70,83)],
              [(91,115),(101,110),(124,106)],[(83,132),(73,122),(72,112)],
              [(37,125),(19,121),(8,111)],[(68,144),(60,131),(43,124)]]:
        stroke('edge','338b79 98b350',p,.65,-31,40,'leaf')
    stroke('round','56896d b9d35f',[(24,105),(22,100),(21,91)],.8,profile='leaf')
    stroke('tip','fb7c24',[(22,97),(20,93),(19,90)])
    def flower(x,y,scale,phase):
        def polar(a,r):
            a=np.radians(a+phase)
            return (x+r*scale*np.cos(a),y+r*scale*np.sin(a)*.84)
        for a,r,c in [(-92,31,'fd9e25 ef4d22'),(-56,33,'ff6922 e62e25'),
                 (-128,31,'f74325 ca2126'),(-157,28,'ff9932 fc4822'),
                 (-23,28,'ffd345 ff751c'),(5,26,'ff9f21 e9371e'),
                 (168,28,'ef2925 db2924'),(140,31,'ff842c f23e27'),
                 (39,30,'ffac22 ff4522'),(110,26,'ff6225 d22620'),(74,29,'ff9e1c ff6316')]:
            path=[polar(a-8,r),polar(a,r*.82),polar(a+7,r*.51),polar(a-1,-3.2)]
            stroke('edge',c,path,.80,12,-33,'even')
        for a in (172,-70,14,124):
            stroke('tip','ffdb76', [polar(a-12,26),polar(a,27.5),polar(a+9,24)],.76,profile='even')
        stroke('round','62202c 271d31',[(x-4,y-2),(x,y-3),(x+5,y)],.74)
        stroke('round','1c2132 342132',[(x+6,y+2),(x,y+4),(x-6,y)],.68)
        for a in [-170,-112,-53,19,58,132]:
            stroke('tip','ffc237' if a<25 else 'e78a25',[polar(a,4),polar(a+5,10.4)],.84,profile='even')
    flower(103,81,.76,21)
    flower(49,49,1.1,-12)
    return ''.join(score)

def shoot(scene):
    a=np.array(list(poses(scene)))
    on=np.flatnonzero(a[:,1]==1)
    lines=[]
    for i in range(289):
        t=i/288
        f=min(1,t/.86)
        k=on[int(f*(len(on)-1))] if f<1 else len(a)-1
        z=ease((t-.59)/.19)*(1-ease((t-.80)/.18))
        az=-8+8*ease(t)
        tilt=23+10*z-23*ease((t-.79)/.21)
        lines.append(f'{k} {500-20*z} {500-20*z} 0 {az} {tilt} {137-54*z}')
    os.environ['MOBICAT_PACKED_VIEW']='1'
    os.environ.setdefault('OMP_NUM_THREADS','5')
    render(scene,lines)
if __name__=='__main__':
    import sys
    path=Path(sys.argv[1])/'Poppies'
    if 'render' not in sys.argv:capture(study(),path,os.environ.get('MOBICAT_BACKEND','cpu'))
    shoot(path.with_suffix('.scene'))
