"""Decode the full studio cut and verify its contact ledger and closing shot."""
import csv,json,subprocess as sp
from pathlib import Path
import numpy as np

file='Studio.mp4'
frames=int(Path('duration.txt').read_text())
v,a=json.loads(sp.check_output(['ffprobe','-v','error','-show_streams','-of','json',file]))['streams']
assert v['codec_name']=='h264' and (v['width'],v['height'])==(1080,1920)
assert int(v['nb_frames'])==frames<=2160 and a['codec_name']=='aac'
assert all(abs(float(s['duration'])-frames/24)<.04 for s in (v,a))
marks=list(map(json.loads,open('marks.jsonl')))
events=np.loadtxt('exposures.txt',dtype=int,skiprows=1)
assert (np.diff(events[:,1])>=0).all() and events[-1,1]==len(marks) and sum(events[:,2])==frames
shots=json.load(open('features.json'))
sounds=json.load(open('inserts.json'))
assert [x[2] for x in sounds]==[i for s in shots for i in s['ids']]
assert sum(events[:,0]==2)==len(sounds)
trace=list(csv.DictReader(open('trace.csv')))
assert len(trace)==len(marks) and all(int(d['native_contacts'])>0 for d in trace)
assert all(len(s['visible'])>=2 for s in shots)
z=sp.check_output(['ffmpeg','-nostdin','-v','error','-xerror','-threads','4','-i',file,
    '-map','0:v','-vf','scale=54:96:flags=area','-f','rawvideo','-pix_fmt','gray','-',
    '-map','0:a','-f','null','-'])
g=np.frombuffer(z,'u1').reshape(-1,96,54).astype(float)
assert len(g)==frames and g.std((1,2)).min()>2
assert np.abs(g[-1]-g[-15]).mean()<2
print('Verified',file,frames,'frames,',len(shots),'passages,',len(sounds),'contacts')
