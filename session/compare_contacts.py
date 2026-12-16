"""Build an offline viewer from actual native contact buffers. No filtering of pigment."""
import numpy as np, csv, json, base64, io
from PIL import Image
from pathlib import Path
events=json.load(open('Amberlight.inserts.json'))
moves=[json.loads(s) for s in open('marks.jsonl')]
balance=list(csv.DictReader(open('balance.csv')))
names=dict(bib='Chest',ear='Ear',brow='Brow',cheek='Cheek',muzzle='Muzzle',nose='Nose',iris='Iris',glint='Catchlight',whisker='Whisker')
items=[]
for start,n,i in events:
 m=moves[i]
 assert m['load']>0
 b=balance[i]
 assert float(b['fresh_ul'])>0
 def read(side):
  with open('patch'+str(i)+side,'rb') as f:
   x,y,w,h=np.fromfile(f,'i',4)
   a=np.fromfile(f,'u1').reshape(h,w,8)
  return a[:,:,2::-1].copy()
 a,c=read('a'),read('b')
 # Find a 24 mm-wide window with an appreciable color change.
 from scipy.ndimage import uniform_filter
 d=np.max(abs(a.astype(float)-c),axis=2)
 score=uniform_filter(d,size=242)
 y,x=np.unravel_index(np.argmax(score[290:-290,290:-290]),score[290:-290,290:-290].shape)
 assert score[y+290,x+290]>0
 def encode(q):
  f=io.BytesIO()
  Image.fromarray(q[y:y+580,x:x+580]).save(f,'PNG')
  return 'data:image/png;base64,'+base64.b64encode(f.getvalue()).decode()
 # Optional false color, keyed to the maximum absolute channel change.
 field=np.clip(d/24,0,1)
 heat=np.uint8(np.array([24,29,32])+field[...,None]*[231,167,78])
 items.append(dict(heat=encode(heat),name=names[m['shot']],time=round(start/24,1),number=i+1,
  pickup=round(float(b['pickup_ul']),3),returned=round(float(b['returned_ul']),3),
  fresh=round(float(b['fresh_ul']),3),before=encode(a),after=encode(c)))
assert len(items)==8
Path('Amberlight-Blends.html').write_text(Path('contacts.html').read_text().replace('CONTACTS_HERE',json.dumps(items)))
