"""Convert the emblem mask to tube centerlines for Blender."""
import numpy as np, json, math
from PIL import Image
from pathlib import Path
base=Path(__file__).resolve().parent
a=np.array(Image.open(base/'cat-mask.png').convert('L'))>64
y,x=np.ogrid[:470,:470]
a&=(x-234.5)**2+(y-234.5)**2<214**2
for _ in range(25):
    changes=0
    for phase in [0,1]:
        b=[np.roll(a,(i,j),axis=(0,1)) for i,j in [(1,0),(1,-1),(0,-1),(-1,-1),(-1,0),(-1,1),(0,1),(1,1)]]
        nn=sum(b);r=sum([~b[i]&b[(i+1)%8] for i in range(8)])
        p,q,s,t=np.roll(b,phase*2,axis=0)[::2]
        drop=a&(nn>=2)&(nn<=6)&(r==1)&~(p&q&s)&~(q&s&t)
        changes+=drop.sum();a[drop]=False
    if not changes:break
P=set(zip(*np.where(a)))
adj={p:set() for p in P}
for i,j in sorted(P):
    for di,dj in ((0,1),(1,0),(1,1),(-1,1)):
        q=(i+di,j+dj)
        if q not in P:continue
        if di and dj and ((i+di,j) in P or (i,j+dj) in P):continue
        adj[i,j].add(q);adj[q].add((i,j))
paths=[]
for p in sorted(P,key=lambda k:(len(adj[k])==2,k)):
    while adj[p]:
        path=[p];last=p
        while adj[last]:
            nxt=min(adj[last]);path.append(nxt)
            adj[nxt].remove(last);adj[last].remove(nxt);last=nxt
            if len(adj[last])!=1:break
        if len(path)<3:continue
        v=np.array(path,float)
        for j in range(3):v[1:-1]=(v[2:]+v[:-2]+v[1:-1]*2)*.25
        paths.append(np.round((v-234.5)/235,5).tolist())
(base/'tubes.json').write_text(json.dumps(paths,separators=(',',':')))
print(len(paths),sum(map(len,paths)))
