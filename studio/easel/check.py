"""Check cut order, counts and stream integrity for a 71.25 s easel study."""
from pathlib import Path
import csv,json,subprocess as sp,sys,numpy as np
title=sys.argv[1]
marks=Path('marks.jsonl').read_text().splitlines()
n,*lines=Path(title+'.frames').read_text().splitlines()
events=[list(map(int,line.split())) for line in lines]
assert int(n)==len(marks)==events[-1][1]
assert events[0][1]==0 and events[0][0]==events[-1][0]==0
assert all(a[1]<=b[1] for a,b in zip(events,events[1:]))
assert sum(e[2] for e in events)==1710
inserts=[e for e in events if e[0]==2]
if title.endswith('Clean'):
    assert not inserts
else:
    assert len(inserts)==8 and sum(e[2] for e in inserts)<.36*1710
    assert [e[1] for e in inserts]==[json.loads(Path("macros.json").read_text())[j] for j in range(8)]
    with open('balance.csv') as f: volumes=list(csv.DictReader(f))
    assert len(volumes)==len(marks)
    for _,i,_,_ in inserts:
        assert json.loads(marks[i])['load']>0 and float(volumes[i]['fresh_ul'])>0
trace=list(csv.DictReader(open('trace.csv')))
assert len(trace)==len(marks) and all(int(d['native_contacts'])>0 for d in trace)
for file,w in [(title+'.mp4',1080),(title+'-Mobile.mp4',540)]:
    meta=json.loads(sp.check_output(['ffprobe','-v','error','-show_streams','-of','json',file]))
    v,a=meta['streams']
    assert v['codec_name']=='h264' and (v['width'],v['height'])==(w,w*16//9)
    assert float(v['duration'])<=90 and float(a['duration'])<=90
    assert int(v['nb_frames'])==1710 and a['codec_name']=='aac'
    assert abs(float(v['duration'])-71.25)<.02 and abs(float(a['duration'])-71.25)<.04
    z=sp.check_output(['ffmpeg','-nostdin','-v','error','-xerror','-threads','4','-i',file,'-map','0:v','-vf','scale=54:96:flags=area','-f','rawvideo','-pix_fmt','gray','-','-map','0:a','-f','null','-'])
    g=np.frombuffer(z,'u1').reshape(-1,96,54)
    assert len(g)==1710 and g.std((1,2)).min()>5
    # Overall brightness and contrast vary with the painting.
    if not title.endswith('Clean'):
        assert np.abs(g[0].astype(float)-g[-1]).mean()>20
        assert np.abs(g[-1].astype(float)-g[1379]).mean()>15
    assert np.abs(g[-1].astype(float)-g[-18]).mean()<1.25
    print(file,Path(file).stat().st_size,len(g),'frames',len(inserts),'brush shots')
