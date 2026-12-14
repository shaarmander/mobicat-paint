"""Detachment, volume and film contact checks for the local 3D mode."""
import io
import runpy
import struct
import subprocess
import tempfile
from pathlib import Path
import numpy as np
from canvas import capture, frames, ROOT

def audit(scene,keys):
    track=scene.with_suffix('.cam')
    track.write_text(''.join(f'{i} 500 500 1 -35 61 9\n' for i in keys))
    csv=subprocess.check_output([ROOT/'canvas-view',scene,track,'128','audit'])
    rows=np.genfromtxt(io.BytesIO(csv),delimiter=',',names=True)
    assert np.array_equal(rows['frame'],keys)
    assert np.isfinite(rows['relative_error']).all()
    assert rows['relative_error'].max()<2e-5
    return rows

with tempfile.TemporaryDirectory() as directory:
    folder=Path(directory)
    # Verify volume with a changing lower boundary, coincident particles,
    # disjoint patches, a thin taper, and a completely empty frame.
    scene=folder/'geometry.scene'
    a=[500,500,.036,.00125,230,185,20,.65]
    b=[500,500,.036,.00125,100,135,30,.65]
    c=[503,500,1.1,.00125,30,115,163,.44]
    taper=[[500+.03*i,500,.044+.09*i,.0013-.00008*i,230,185,20,.65] for i in range(13)]
    cases=[[],[a],[c],[a,b],[a,b,c],taper]
    with scene.open('wb') as f:
        f.write(struct.pack('<4sII',b'MPC6',1000,1))
        for i,particles in enumerate(cases):
            cloth=np.zeros((101,101),'<f4')
            cloth[49:52,49:52]=np.arange(-1,2)*(.24*i)
            f.write(bytes(60)+cloth.tobytes()+bytes(32+4000))
            f.write(struct.pack('<6i',8,0,0,0,0,0)+bytes(48))
            f.write(struct.pack('<i',len(particles)))
            f.write(np.array(particles,dtype='<f4').tobytes())
    result=audit(scene,list(range(len(cases))))
    assert list(result['patches'])==[0,1,1,1,2,1]
    assert np.allclose(result['surface_nL'],[sum(p[3] for p in case)*15.625 for case in cases],rtol=2e-5)

    scene=folder/'lift.scene'
    capture((ROOT/'Lift-3E1.paint').read_text(),scene,'tight',8)
    clearance=runpy.run_path(str(ROOT/'test-canvas.py'))['audit']
    clearance(scene)
    mass=[];angles=[];keys=[];seen=False
    for i,(pose,hairs,z,g,stats,particles) in enumerate(frames(scene,True,True)):
        assert particles.shape[1]==8
        assert np.isfinite(particles).all() and np.all(particles[:,3]>0)
        if len(particles):
            angles.extend(particles[:,7]);keys.append(i)
            mass.append(particles[:,3].sum(dtype=float)*15.625)
            if pose[2]==0 and np.ptp(particles[:,2])>.45:seen=True
    assert seen and np.ptp(angles)>.3 and len(particles)==0
    assert stats[9]>0 and stats[10]>0 and min(mass)>0
    rows=audit(scene,keys)
    assert np.allclose(rows['inventory_nL'],mass,rtol=1e-7)
    print('Local 3D oil passed',len(rows),'active frames. Max mesh discrepancy',rows['relative_error'].max())
