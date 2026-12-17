"""Compare transfer across the same wet seam, with isolated disposable files."""
import csv
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

import numpy as np


def pull(a, b, w, paint='ae8a71', load=0, tool='filbert'):
    return dict(tool=tool, path=[[*a, w], [*b, w]], pressure=.95, paint=paint,
                load=load, body=.4, exchange=1.52 if load==0 else .06, speed=49,
                wipe=1, origin=1, action='manual')


def sample(im):
    # Maximum contrast across 1 mm, averaging 9.5 mm along the wet boundary.
    rgb=im[962:1038,820:1180].copy().view('uint8').reshape(76,360,4)[:,:,2::-1]
    profile=(rgb @ [.2126,.7152,.0722]).mean(0)
    return float(abs(profile[104:264]-profile[96:256]).max())


def swatches(solver, folder, enabled):
    root=Path(__file__).resolve().parent
    env=dict(os.environ, MOBICAT_MODE='clean', MOBICAT_CROSSFLOW=str(int(enabled)),
             PYTHONPATH=str(root.parent), OPENBLAS_NUM_THREADS='1')
    a=pull((451,385),(451,615),110,'664236',48,'flat')
    b=pull((549,385),(549,615),110,'eed6ae',48,'flat')
    along=pull((494,421),(494,579),68)
    x=pull((417,500),(575,500),68)
    y=pull((575,500),(417,500),68)
    tone=pull((494,421),(494,579),43,'b28d71',12)
    results={}
    for name,passes in dict(parallel=[along],across=[x],reverse=[x,y,x],midtone=[tone,x,y]).items():
        (folder/'marks.jsonl').write_text(''.join(json.dumps(m)+'\n' for m in [a,b,*passes]))
        for cmd in ([sys.executable,root/'score.py'],[solver]):
            subprocess.run(cmd,cwd=folder,env=env,check=True)
        with (folder/'balance.csv').open() as f:
            ledger=list(csv.DictReader(f))
        assert len(ledger)==2+len(passes)
        assert all(float(row['fresh_ul'])==0 for row,m in zip(ledger[2:],passes) if m['load']==0)
        with (folder/'paint.bin').open('rb') as f:
            im=np.zeros((2000,2000),dtype='<u4')
            for i in range(len(ledger)):
                left,top,w,h=map(int,np.fromfile(f,'<i4',4))
                im[top:top+h,left:left+w]=np.fromfile(f,'<u4',w*h).reshape(h,w)
                f.seek(w*h,1)
                if i==1:
                    value=sample(im)
                    assert results.setdefault('before',value)==value
            results[name]=sample(im)
    assert results['reverse']<results['across']<results['parallel']<results['before']
    return results


if __name__=='__main__':
    solver=Path(sys.argv[1]).resolve()
    with tempfile.TemporaryDirectory() as scratch:
        off,on=[swatches(solver,Path(scratch),enabled) for enabled in (False,True)]
    print(json.dumps(dict(independent=off,coupled=on),indent=2))
    assert on['before']==off['before']
    assert on['parallel']<off['parallel']*.96
    assert abs(on['across']-off['across'])<1
