import os
import json, numpy as np, struct
from studio.oil import spline,spectrum,TYPES
from studio.medium import ferrule
G=[json.loads(l) for l in open('marks.jsonl')]
heroes=[i for i,d in enumerate(G) if d.get('close')]
if os.environ.get("MOBICAT_MODE")=="clean":
 heroes=[]
else:
 assert len(heroes)>=8
json.dump(heroes,open('macros.json','w'))
with open('heroes','w') as f:
 print(len(G),file=f)
 for i in heroes:
  p,l=spline(G[i]['path']);x,y=[np.interp(.5,p[:,3],p[:,q]) for q in range(2)]
  print(i,round(x*6),round(y*6),file=f)
# Physical brush identity, cleaning fraction, optional finite dose and wet exchange.
# IDs survive tool changes. Reusing another tool requires a separate ferrule.
import math
def number(value, low, high):
    x=float(value)
    if not math.isfinite(x) or not low<=x<=high:raise ValueError(value)
    return x

ids={}
tools=set()
clock=0.
with open('score.bin','wb') as f,open('brush.txt','w') as ctl:
 for i,d in enumerate(G):
  p,l=spline(d['path']);tool=d['tool'];roots,shape=ferrule(tool)
  k=spectrum(d['paint']);v=spectrum(d['other']) if d.get('other') else k
  key=(tool,str(d.get('brush',0)))
  brush=ids.setdefault(key,len(ids))
  load=number(d['load'],0,1000)
  pressure=number(d['pressure'],0,5)
  speed=number(d.get('speed',128),1,2000)
  body=number(d.get('body',.60),.01,20)
  clock+=number(d.get('wait_s',0),0,1e8)
  limit=number(d['supply_ul'],0,1e6) if 'supply_ul' in d else -1
  if limit==0:load=0
  wipe=number(d.get('wipe',min(1.,load/48)),0,1)
  exchange=number(d.get('exchange',1),0,2)
  print(brush,wipe,limit,exchange,file=ctl)
  f.write(struct.pack('<4i32f',i,len(p),TYPES.index(tool),len(roots),l,p[:,2].max(),load,pressure,.054,.86,10,body,speed,clock,.91,*shape,*k,*v))
  clock+=l*.25/speed+.183
  p.tofile(f)
  if tool not in tools:roots.tofile(f);tools.add(tool)
# The same plans can be used by the overhead and easel renderer.
with open('intent.txt','w') as out:
 for i,d in enumerate(G):
  print(d.get('action','manual'),d.get('origin',i),file=out)
