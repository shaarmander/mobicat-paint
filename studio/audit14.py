"""Numerical controls and texture diagnostics for the CPU study."""
import json
import resource
import tempfile
import time
import sys
from pathlib import Path

import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter
from .sheet import Sheet
from .oil import Mark


def window_test():
    with tempfile.TemporaryDirectory() as temp:
        path=Path(temp)/"test.db"
        t=time.monotonic()
        with Sheet(path,window=448) as s:
            tr=s.mark(Mark([(472,500,10),(528,500,10)],'fe8414','round',load=80,pressure=1.1,speed=64))
            tr.update(wall_s=time.monotonic()-t,canvas_pixels=s.side,pitch_um=s.pitch*250,
                      flat_state_bytes=s.side**2*44*4,stored_bytes=path.stat().st_size)
        with Sheet(path,window=448) as s:
            s.mount(4776,4776)
            tr.update(min_column_peak_um=float(s.board.depth.max(0).min()),
                      balance_ul=s.volume()-tr['deposited_ul']+tr['picked_ul'],
                      peak_process_mib_linux=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024)
            assert tr['min_column_peak_um']>0 and abs(tr['balance_ul'])<1.e-5
        return tr


def texture(h):
    # Directional slope energy in the interior of the straight stroke.
    q=h[190:251,140:300].astype(float)
    filt=gaussian_filter(q,.6)-gaussian_filter(q,3.8)
    across,along=np.gradient(filt,25)
    freq=np.fft.rfftfreq(q.shape[0],25)
    power=np.mean(abs(np.fft.rfft((q-q.mean(0))*np.hanning(len(q))[:,None],axis=0))**2,axis=1)
    band=(freq>=1/600)&(freq<=1/70)
    return dict(peak_in_70_to_600_um_band=float(1/freq[band][power[band].argmax()]),
                filtered_across_rms_slope=float(np.sqrt(np.mean(across**2))),
                filtered_along_rms_slope=float(np.sqrt(np.mean(along**2))),
                interior_range_um=[float(q.min()),float(q.max())],
                reference='https://doi.org/10.3390/s20216269',
                scope='Qualitative comparison only. Different materials and protocol. No matched physical calibration.')


def report(folder,baseline):
    out={'sheet':window_test(),'shots':{}}
    for k in ['gold','furrow','pull','steel','lift','lantern']:
        d=folder/k
        st=json.loads((d/'stats.json').read_text())
        a=np.loadtxt(d/'samples.csv',delimiter=',')
        st.update(peak_twist_rad=float(a[:,2].max()),peak_bow_um=float(a[:,5].max()),
                  peak_contact_count=int(a[:,4].max()))
        if k=='steel':
            st['edge_samples']=st.pop('hairs')
        assert abs(st['balance_ul'])<2.e-4
        out['shots'][k]=st
    out['furrow']=texture(np.load(folder/'furrow/height.npy'))
    out['lantern_cross_section']={}
    for k in ['old','new']:
        profile=np.load(folder/(k+'-depth.npy'))[280:520,400]
        out['lantern_cross_section'][k]=dict(pitch_um=25,source_pitch_um=250000/1800 if k=='old' else 25,
            rms_step_um=float(np.sqrt(np.mean(np.diff(profile)**2))),range_um=[float(profile.min()),float(profile.max())])
    a=np.array(Image.open(baseline/'original.png').convert('RGB'),dtype='i2')
    b=np.array(Image.open(folder/'full/hybrid.png').convert('RGB'),dtype='i2')
    y,x=np.nonzero((a!=b).any(2))
    out['painting']=dict(marks=790,studio_indices_zero_based=[531,532,533,534,535],
                          dense_marks=785,studio_pitch_um=250000/9000,image_side=len(a),changed_pixels=len(x),
                          changed_pixel_bounds_xy_inclusive=[int(x.min()),int(y.min()),int(x.max()),int(y.max())],
                          max_channel_difference=int(np.abs(a-b).max()))
    ledger=folder/'full/ledger.json'
    if ledger.exists():
        out['painting']['ledger']=json.loads(ledger.read_text())
    return out


if __name__=='__main__':
    d=Path(sys.argv[1])
    print(json.dumps(report(d,Path(sys.argv[2]) if len(sys.argv)>2 else d),indent=2))
