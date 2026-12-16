from pathlib import Path
import csv,json,numpy as np,subprocess as sp
from PIL import Image
data=list(csv.DictReader(open('trace.csv')))
p=np.fromfile("poses.bin","f").reshape(-1,1630);m=np.fromfile("meta.bin",'i').reshape(-1,3)
f=p[m[:,0]+m[:,1]//2]
assert len(m)==3535 and len(data)==len(open("marks.jsonl").readlines()) and len(data)<=json.loads(Path('plan.json').read_text())['budget']
assert set(f[:,0])==set(range(len(data)+1))
assert all(int(d["native_contacts"])>0 for d in data)
assert np.all(np.diff(f[:,0])>=0)
for i,(a,b,*_) in zip(json.load(open('macros.json')),json.load(open('cuts.json'))):
 assert np.all(f[a:b,0]==i) and np.all(m[a:b,2]==6)
print(len(data),sum(int(d['native_contacts'])>0 for d in data),'contact',sum(int(d['local_volumes']) for d in data),'volume')
assert Image.open('Amberlight-6K.jpg').size==(6000,6000)
