"""Repeat the 35 mm wet-film tracer experiment on the 1,616-hair brush."""
import json
import time

import numpy as np

from .oil import Board, Mark, spectrum


def experiment():
    n=2000
    with Board(n,200,solver='coupled') as b:
        for y in range(0,n,100):
            box=(0,y,n,100)
            a=b.saved(box)
            a[:,:,20]=100
            a[:,:,21:30]=spectrum('406090')
            a[:,989:1011,21:30]=spectrum('e83e1a')
            a[:,:,39:]=[.31,54000,1,.6,10]
            b.saved(box,a)
        b.depth[:]=100
        before=b.volume()
        m=Mark([(30,100,60),(100,100,60),(170,100,60)],'ebd553',tool='flat',
               speed=100,pressure=.9,load=0,pickup=0)
        start=time.perf_counter()
        v=b.mark(m)
        elapsed=time.perf_counter()-start
        after=b.saved((0,944,n,112))
        k0,k1=spectrum('406090')[1],spectrum('e83e1a')[1]
        mass=sum(after[:,:,i].astype(float)*(after[:,:,i+2]-k0)/(k1-k0) for i in [0,10,20]).sum(axis=0)
        shift=(mass@np.arange(n)/mass.sum()-(n-1)/2)*b.pitch*250
        row=b.depth[:,611:1389].mean(axis=1)-100
        assert abs(b.volume()-before)<1.e-4 and not v.pickup and not v.ink
        assert shift>0 and row.min()<0<row.max() and len(v.fibres)==1616
        return dict(seconds=elapsed,steps=v.steps,dx_um=b.pitch*250,hairs=len(v.fibres),
                    tracer_shift_um=shift,volume_delta_ul=b.volume()-before,
                    average_profile_peak_um=float(row.max()),average_profile_trough_um=float(row.min()),
                    max_bow_um=float(-v.raw[:,:,5].min()))

if __name__=='__main__':
    print(json.dumps(experiment(),indent=2))
