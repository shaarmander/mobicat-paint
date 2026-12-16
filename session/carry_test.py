"""A/B test. Vary only the upstream pigment and check the downstream result."""
from pathlib import Path
import os,subprocess as sp,numpy as np,tempfile,csv,json,sys
root=Path(__file__).resolve().parent
def draw(colour,folder):
    def stroke(paint,path,load,tool):
        return dict(paint=paint,other=None,tool=tool,path=path,pressure=.84,load=load,wipe=1)
    # Enter the dry-brush branch used from the tenth stroke onward.
    score=[stroke('967552',[[20,30+j*8,4],[48,30+j*8,4]],15,'round') for j in range(9)]
    score+=[stroke(colour,[[449,364,116],[449,636,116]],46,'flat'),
           stroke('bd9670',[[555,364,116],[555,636,116]],46,'flat'),
           stroke('e2d5bc',[[417,440,48],[586,440,48]],0,'filbert'),
           stroke('e2d5bc',[[417,500,48],[586,500,48]],12,'filbert'),
           stroke('e2d5bc',[[417,560,48],[586,560,48]],46,'filbert')]
    (folder/'marks.jsonl').write_text(''.join(json.dumps(v)+'\n' for v in score))
    env=dict(os.environ,MOBICAT_MODE='clean',PYTHONPATH=str(root.parent),OMP_NUM_THREADS='5')
    sp.run([sys.executable,root/'score.py'],cwd=folder,env=env,check=True)
    sp.run([root/os.environ.get('SOLVER','surface')],cwd=folder,env=env,check=True)
    trace=list(csv.DictReader((folder/'trace.csv').read_text().splitlines()))
    assert all(int(s['native_contacts'])>0 for s in trace)
    print('upstream',colour,'pickup uL',*[float(x['pickup_ul']) for x in trace[-3:]])
    # Measure from the actual last differing column before any crossing.
    final=np.fromfile(folder/'paint.bin',dtype='<u4',offset=(folder/'paint.bin').stat().st_size-16000000).reshape(2000,2000)
    pre=np.zeros_like(final)
    with open(folder/'paint.bin','rb') as f:
        for i in range(11):
            x,y,w,h=map(int,np.fromfile(f,'<i4',4))
            pre[y:y+h,x:x+w]=np.fromfile(f,'<u4',w*h).reshape(h,w)
            f.seek(w*h,1)
    if os.environ.get('SWATCH'):
        np.save(os.environ['SWATCH']+colour,final)
    return final,pre
with tempfile.TemporaryDirectory() as tmp:
    (a,before_a)=draw('ae321c',Path(tmp));(b,before_b)=draw('164798',Path(tmp))
    assert (a[860:900,875:960]!=b[860:900,875:960]).sum()>2000
    for y,load in [(440,0),(500,12),(560,46)]:
        rows=slice(y*2-24,y*2+24)
        edge=np.where(before_a[rows]!=before_b[rows])[1].max()
        # 8 movie texels/mm. Start 1 mm beyond the furthest upstream pigment.
        cut=np.s_[rows,edge+8:edge+88]
        assert not np.any(before_a[cut]!=before_b[cut])
        print('load',load,'edge',edge,'changed downstream RGB pixels',int((a[cut]!=b[cut]).sum()),'of',a[cut].size,
              'affected by pass',int((a[cut]!=before_a[cut]).sum()))
        delta=abs(a.view('u1').reshape(2000,2000,4)[rows,:,:3].astype(float)-b.view('u1').reshape(2000,2000,4)[rows,:,:3])
        near=delta[:,edge+8:edge+16].mean()
        far=delta[:,edge+88:edge+96].mean()
        print('mean |change| per RGB channel, 1–2 mm and 11–12 mm',round(near,3),round(far,3))
        if os.environ.get('SOLVER')=='baseline':
            assert not (a[cut]!=b[cut]).any()
        else:
            assert (a[cut]!=b[cut]).mean()>.8 and near>far>0
