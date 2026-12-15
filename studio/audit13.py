"""Quantitative cross-checks for the native 25 um stroke. Run on CPU or CUDA."""
import json
import os
import time
from dataclasses import replace

import numpy as np

from .oil import Board,Mark,spectrum
from .test_coupled import mass,strip


def run(mark, dx=25, spacing=.72, wet=False, compliance=1):
    n=round(11200/dx)
    box=(0,0,n,n)
    with Board(n,44.8,solver="coupled",compliance=compliance,step_fraction=spacing) as b:
        if wet:
            initial=strip(b,100)
            oil0=mass(initial[:,:,:30])
        else:
            oil0=np.zeros(10)
        responses=[]
        def sample(f):
            responses.append([float(f.cells[:,:,31].max()),float(f.fibres[:,23].max()),float(f.fibres[:,10].sum())])
        start=time.perf_counter()
        v=b.mark(mark, samples=5, capture=sample)
        elapsed=time.perf_counter()-start
        final=b.saved(box)
        total0=oil0+mass(v.initial_fibres[:,:10])
        total1=mass(final[:,:,:30])+mass(v.fibres[:,:10])
        h=b.depth-(100 if wet else 0)
        row=h[:,n*5//16:n*11//16].mean(axis=1)
        data=dict(speed_mm_s=mark.speed,pressure=mark.pressure,body=mark.body,load=mark.load,step_cells=spacing,
                  dx_um=b.pitch*250,steps=v.steps,seconds=elapsed,
                  deposited_ul=v.ink,pickup_ul=v.pickup,net_ul=float(h.sum(dtype=float)*v.cell_ul),
                  peak_um=float(h.max()),mean_profile_high_um=float(row.max()),mean_profile_low_um=float(row.min()),
                  volume_error_ul=float((total1[0]-total0[0])*v.cell_ul),
                  pigment_error_max_fraction=float(np.max(np.abs(total1[1:]-total0[1:])/np.maximum(1,total0[1:]))),
                  peak_bow_um=float(-v.raw[:,:,5].min()),peak_lag_um=max(q[1] for q in responses),
                  max_sampled_bridge_ul=max(q[2] for q in responses)*v.cell_ul)
        if wet and mark.load==0 and mark.pickup==0:
            k0,k1=spectrum('114674')[1],spectrum('fc872a')[1]
            weight=sum(final[:,:,j]*(final[:,:,j+2]-k0)/(k1-k0) for j in (0,10,20))
            weight=weight[n//2-10:n//2+10].sum(axis=0)
            data['tracer_shift_um']=float((weight@np.arange(n)/weight.sum()-(n-1)/2)*b.pitch*250)
        return data


def report():
    m=Mark([(8,22,10),(36,22,10)],'cf3715',tool='round',load=80,speed=80,pressure=1)
    results={}
    for label,kw in [('hover',{'pressure':0}),('light',{'pressure':.3}),('normal',{}),('heavy',{'pressure':1.5}),
                     ('slow',{'speed':25}),('fast',{'speed':250}),('soft',{'body':.12}),('stiff',{'body':.94}),
                     ('half_load',{'load':40})]:
        results[label]=run(replace(m,**kw))
    dry=replace(m,load=0,pickup=0)
    results['push']=run(dry,wet=True)
    results['reverse']=run(replace(dry,path=m.path[::-1]),wet=True)
    results['rigid']=run(dry,wet=True,compliance=0)
    results['half_step']=run(m,spacing=.36)
    results['fine_grid']=run(m,dx=20)
    return {'backend':os.environ.get('MOBICAT_BACKEND','cpu'),'tests':results}


if __name__=='__main__':
    print(json.dumps(report(),indent=2))
