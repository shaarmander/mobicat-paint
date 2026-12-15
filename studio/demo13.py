"""Record live macro views of the coupled solver, including the release."""
import ctypes as ct
import json
import sys
import time
from pathlib import Path

import numpy as np
from PIL import Image

from .medium import ferrule
from .oil import Board, Mark, P, ROOT, spectrum

lens = ct.CDLL(str(ROOT/'studio/liblens13.so'))
lens.macro13.argtypes = [P]*3 + [ct.c_int]*2 + [ct.c_float] + [ct.c_int]*2 + [ct.c_float]*5 + [P]
lens.macro13.restype = None


def draw(b, cells, fibres, tool, width=4400, angle=65, centre=(5520,5500), w=720, h=1280, ux=-1):
    frame = np.empty((h, w, 3), np.uint8)
    roots = ferrule(tool)[0]
    lens.macro13(cells.ctypes.data, fibres.ctypes.data if fibres is not None else None,
                 roots.ctypes.data, b.side, 0 if fibres is None else len(fibres), b.pitch * 250,
                 w, h, *centre, width, angle, ux, frame.ctypes.data)
    return Image.fromarray(frame)


def prime(b, base='153667', film=80, band=False):
    box = (0,0,b.side,b.side)
    cells = b.saved(box)
    cells[...,20] = film
    cells[...,21:30] = spectrum(base)
    if band:
        cells[:,202:240,21:30] = spectrum('ffc054')
    cells[...,39:] = [.31,54000,1,.6,10]
    b.saved(box, cells)
    b.depth[:] = film


def record(folder, name, m, count, style='plain', width=4020, angle=49, centre=(5600,5500)):
    start=time.perf_counter()
    dest=folder/name
    dest.mkdir(exist_ok=True, parents=True)
    with Board(448,solver='coupled') as b:
        box=(0,0,b.side,b.side)
        if style=='blend':
            prime(b,'103f5c',51)
        if style=='push':
            prime(b,'2b7792',100,True)
        if style=='pickup':
            a=b.saved(box)
            a[:,262:338,20]=125
            a[:,262:338,21:30]=spectrum('cf3421')
            a[:220,262:338,21:30]=spectrum('f39914')
            a[:,262:338,39:]=[.3,54000,1,.45,9]
            b.saved(box,a)
            b.depth[:]=a[:,:,20]
        before=b.volume()
        sections=[]
        def save(cells,hairs,i):
            im=draw(b,cells,hairs,m.tool,width,angle,centre,w=810,h=1440)
            im=im.resize((720,1280),Image.Resampling.LANCZOS)
            im.save(dest/f'{i:03d}.jpg',quality=96,subsampling=0)
        def capture(f):
            # Live surface and shaft state. The extra frames after separation
            # move the tool out of view in air without changing the film.
            save(f.cells,f.fibres,f.index)
            sections.append(f.cells[155:286,223,0:30:10].sum(axis=1).copy())
            if f.index==count-1:
                for j in range(1,10):
                    a=f.fibres.copy()
                    a[:,22]+=j*460
                    a[:,21]+=j*6
                    save(f.cells,a,f.index+j)
                    sections.append(sections[-1])
        v=b.mark(m,capture=capture,samples=count)
        assert len(sections)==count+9
        np.save(dest/'section.npy',np.array(sections))
        info={'frames':count+9,'loaded':m.load,'speed':m.speed,'pressure':m.pressure,
              'pickup':v.pickup,'deposit':v.ink,'net':b.volume()-before,
              'min':float(b.depth.min()),'peak':float(b.depth.max()),'steps':v.steps,
              'duration':v.seconds,'maxbow':float(-v.raw[:,:,5].min())}
        (dest/'data.json').write_text(json.dumps(info,indent=2))
        print(name,round(time.perf_counter()-start,2),info,flush=True)


def record_all(folder):
    from dataclasses import replace
    basic=Mark([(36,22,10),(8,22,10)],'cf3715',tool='round',load=80,speed=80,pressure=1)
    record(folder,'mix',replace(basic,path=[(35,21,8),(25,23.3,10),(17,21.6,10),(9,22,8)],
              paint='ffd04f',pressure=1.48,load=149,speed=50,pickup=.49),101,'blend',3650,41)
    record(folder,'push',replace(basic,paint='ffffff',pressure=1.0,load=0,pickup=0),102,'push',3080,36)
    for label,kw in [('light',dict(pressure=.3)),('heavy',dict(pressure=1.5)),
                     ('slow',dict(speed=25)),('fast',dict(speed=250))]:
        record(folder,label,replace(basic,**kw),82,'plain',4470,61)
    record(folder,'carry',replace(basic,load=0,pressure=1.5,pickup=.99,speed=37),110,'pickup',3920,46)


if __name__=='__main__':
    record_all(Path(sys.argv[1]))
