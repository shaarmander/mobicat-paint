"""Native integrated regression. Each row starts on an independent patch."""
from pathlib import Path
import csv, json, os, sys, tempfile, subprocess as sp
import numpy as np
root=Path(__file__).resolve().parent

def run(threads):
    strokes=[];index={}
    def stroke(label,x0,x1,y,load=0,tool='filbert',**kw):
        index[label]=len(strokes)
        strokes.append(dict(tool=tool,paint='1a489e',other=None,pressure=kw.pop('pressure',.86),
                path=[[x0,y,21],[x1,y,21]],load=load,**kw))
    settings=[('normal',{}),('low pressure',{'pressure':.38}),('fast',{'speed':280}),
        ('slow',{'speed':45}),('stiff',{'body':1.1}),('wipe',{}),('half',{}),('dry',{'wait_s':259200})]
    for j,(name,kw) in enumerate(settings):
        y=110+80*j
        stroke(name+' ground',185,280,y,48,'flat',wipe=1)
        stroke(name,201,272,y,brush=j,**kw)
        stroke(name+' separate',400,530,y,brush=210+j)
        stroke(name+' unload',600,742,y,brush=j,wipe={'wipe':1,'half':.5}.get(name,0))
    stroke('meter',201,373,819,41,supply_ul=.155,wipe=1)
    stroke('none',201,373,865,41,supply_ul=0,wipe=1)
    with tempfile.TemporaryDirectory() as folder:
        f=Path(folder)
        (f/'marks.jsonl').write_text(''.join(json.dumps(m)+'\n' for m in strokes))
        env=dict(os.environ,OMP_NUM_THREADS=str(threads),PYTHONPATH=str(root.parent),MOBICAT_MODE='clean')
        for args in [[sys.executable,root/'score.py'],[root/'surface']]:
            sp.run(args,cwd=f,env=env,check=True)
        with open(f/'balance.csv') as trace:
            rows=list(csv.DictReader(trace))
        def value(name,col='pickup_ul'):return float(rows[index[name]][col])
        out=[]
        for name,_ in settings:
            assert value(name+' separate','returned_ul')==0
            q=[value(name),value(name+' unload','returned_ul')]
            print(name,*q)
            out.append(q)
        assert value('slow')>value('normal')>max(value('fast'),value('low pressure'),value('stiff'))>0
        assert out[0][1]>0 and out[5][1]==0 and 0<out[6][1]<out[0][1]
        assert abs(value('half unload','wiped_ul')/value('half','tool_remaining_ul')-.5)<1e-7
        assert out[7][0]<out[0][0]*1e-5
        assert abs(value('meter','fresh_ul')-.155)<1e-6 and value('none','fresh_ul')==0
        return np.array(out),np.fromfile(f/'paint.bin','<u4',offset=(f/'paint.bin').stat().st_size-16000000)
if __name__=='__main__':
    a,img=run(5)
    b,img2=run(1)
    np.testing.assert_allclose(a,b,rtol=1e-6)
    assert np.array_equal(img,img2)
    print('Passed, including 1 vs 5 thread replay')
