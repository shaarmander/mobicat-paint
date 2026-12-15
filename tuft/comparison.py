"""Reproduce the wet stroke pairs, dry cantilever test and geometry checks."""
import argparse,json,os,subprocess as sp
from pathlib import Path
import numpy as np
from practice.brushes import ROOT
from .camera import camera,shots
from .strokes import capture,score
from .inspect import scan
from .audit import record
from practice.takes import render

names=('blue','filbert','point','flat')
sides=('previous','coupled')
def source(root,name,side):
    return root/side/(name+'-new.scene')

def run(root):
    for name in names:
        for side in sides:
            os.environ['MOBICAT_COUPLING']='previous' if side=='previous' else 'on'
            os.environ['MOBICAT_AUDIT_CONTACTS']='1'
            capture(score(name,True,tempo=20),source(root,name,side),
                    os.environ.get('MOBICAT_BACKEND','cpu'))

def measure(scene):
    v=record(scene)
    data=[]
    for i,pose,h,contacts in scan(scene):
        data.append(contacts['depth'].flatten())
    a=np.stack(data)
    return dict(hairs=v['hairs'],checks_per_stage=int(v['checks']),
                peak_predicted_um=v['max_overlap_um'],
                correction_events=int(v.get('corrections',0)),
                wet_shear_events=int(v.get('shear_pairs',0)),
                peak_at_paint_um=v['paint_peak_um'],peak_after_oil_um=v['settled_peak_um'],
                recorded_frames=len(data),links_sampled=int(a.size),
                samples_over_10_um=int((a>10).sum()),percent_over_10_um=float(np.mean(a>10)*100),
                samples_over_10_um_by_link=(a.reshape(-1,24)>10).sum(axis=0).tolist(),
                peak_relative_stretch=float(scene.with_suffix('.log').read_text().split('peak-relative-stretch ')[-1].split()[0]),
                recorded_p999_um=float(np.percentile(a,99.9)),recorded_peak_um=float(a.max()),
                deposited_uL=v['deposited_uL'],picked_up_uL=v['pickup_uL'],
                mass_balance_error=v['relative_mass_error'],vertical_reversals=v['vertical_reversals'],
                root_overlaps=v['root_overlaps'],backend=v['engine'],
                **({'transverse':v['transverse']} if 'transverse' in v else {}))

def probe(mode):
    raw=sp.check_output([ROOT/'tuft-probe',str(mode)])
    a=np.frombuffer(raw,'<f4').reshape(221,-1)
    force=a[:,0]
    pos=a[:,1:].reshape(len(a),7,25,3)
    disp=(pos[:,:,-1,0]-pos[0,:,-1,0])*250
    return force,pos,disp

def audit(root):
    report=dict(
        schema='mobicat.paint.contacts.v1',
        method=('Both modes use identical scores and packed hairs. Peak values at paint transfer and '
                'after oil transport include initialization and every substep. The recorded frame '
                'sample counts each segment once at its deepest tapered overlap. The predicted peak '
                'belongs to the earlier force estimate, before the joint solve. Deposition and pickup '
                'are cumulative volumes. A link sample is one hair segment in one saved frame.'),
        units=('Links run from clamp to tip. Recorded overlaps are in microns, stretch and mass errors '
               'are fractions. Flat profiles give width in mm, center mean and relief in microns '
               'and coverage above 5 microns as a fraction.'),
        probe=dict(loaded_hair=1,numbered_from=1,diameter_um=125,gap_um=2,free_length_mm=4,force_mN=.18,held_at_ms=90),
        strokes={})
    for mode,side in enumerate(sides):
        force,q,disp=probe(mode)
        report['probe'][side]=dict(displacement_um_at_90_ms=disp[90].tolist(),
              maximum_tip_compression_um=float(max(0,125-250*np.diff(q[:,:,-1,0],axis=1).min())),
              residual_um_at_220_ms=disp[-1].tolist())
    for name in names:
        before,after=(source(root,name,k) for k in sides)
        if before.with_suffix('.paint').read_bytes()!=after.with_suffix('.paint').read_bytes():
            raise ValueError('Mismatched gestures')
        for a,b in zip(shots(before),shots(after),strict=True):
            if a[0][1]==1:
                np.testing.assert_array_equal(a[0][3:14],b[0][3:14])
                np.testing.assert_array_equal(a[1][:,:3],b[1][:,:3])
                np.testing.assert_array_equal(a[1][:,79:],b[1][:,79:])
        report['strokes'][name]={k:measure(source(root,name,k)) for k in sides}
        print(name,report['strokes'][name]['coupled'],flush=True)
    (root/'Contact-audit.json').write_text(json.dumps(report,indent=2,allow_nan=False)+'\n')

def shoot(root,which):
    os.environ['MOBICAT_PACKED_VIEW']='1'
    os.environ.setdefault('OMP_NUM_THREADS','4')
    for name in which:
        kind='filbert' if name=='wide' else name
        ref=source(root,kind,'previous')
        track=camera(ref,name)
        for side in sides if name=='blue' else ['coupled']:
            scene=source(root,kind,side)
            if name=='wide':
                scene=scene.with_name('wide-new.scene')
                if not scene.exists():scene.symlink_to('filbert-new.scene')
            print(name,side,flush=True)
            render(scene,track)

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('folder',type=Path)
    parser.add_argument('--run',action='store_true')
    parser.add_argument('--audit',action='store_true')
    parser.add_argument('--shoot',nargs='+')
    args=parser.parse_args()
    if args.run:run(args.folder)
    if args.audit:audit(args.folder)
    if args.shoot:shoot(args.folder,args.shoot)
