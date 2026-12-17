"""Convert complete strokes to held exposures interleaved with selected brush contacts."""
import json,sys
from pathlib import Path
import numpy as np
from PIL import Image
import math
ROOT=Path(__file__).resolve().parent
def project(pts):
    A=[];B=[]
    for (x,y),(u,v) in zip(pts,[(0,0),(1,0),(1,1),(0,1)]):
        A.extend([[x,y,1,0,0,0,-x*u,-y*u],[0,0,0,x,y,1,-x*v,-y*v]])
        B.extend([u,v])
    return np.linalg.solve(A,B)
def shelf_ready():
    return all((ROOT/(name+'-shelf.png')).is_file() for name in ('hero','detail'))

def prepare_shelf():
    """Bake empty camera crops once when Blender is available."""
    import shutil, subprocess, sys
    if not shelf_ready() and shutil.which("blender"):
        subprocess.run(["blender","-b","--python-exit-code","1","-P",
                        str(ROOT/"bench_plate.py")],check=True)
    marker=Path("static-shelf")
    if shelf_ready():
        marker.unlink(missing_ok=True)
        return True
    marker.touch()
    print("No Blender or empty shelf crops. Using static tubes in the studio.",file=sys.stderr)
    return False

def pack():
    animated=prepare_shelf()
    for name in ['hero','detail']:
        with Image.open(ROOT/(name+'.png')) as image:
            assert image.size==(1080,1920)
            # Replace the old still-life strip with the bare Cycles shelf.
            image=image.convert('RGB')
            if animated:
                with Image.open(ROOT/(name+'-shelf.png')) as shelf:
                    image.paste(shelf,(0,1312 if name=='hero' else 1310))
            Path(name+'.rgb').write_bytes(image.tobytes())
        cfg=json.loads((ROOT/(name+'.json')).read_text())
        np.savetxt(name+'.matrix', np.r_[project(cfg['face']),project(cfg['tray']),project(cfg['cat']),project(cfg['clock']),cfg['eye']])
    Path('cat.raw').write_bytes(Image.open(ROOT/'cat-mask.png').convert('L').tobytes())
    import csv
    # Only newly charged paint comes from the palette.
    balance=Path('balance.csv')
    fresh=None
    if balance.exists():
        with balance.open() as stream:
            fresh=[float(row['fresh_ul']) for row in csv.DictReader(stream)]
    with open('palette.txt','w') as out:
        for stroke,trace in zip(map(json.loads,open('marks.jsonl')),csv.DictReader(open('trace.csv'))):
            volume=stroke.get('dip_ul')
            if volume is None:
                volume=fresh[int(trace['index'])] if fresh is not None else trace['laid_ul']
            print(int(stroke['paint'],16),int(stroke.get('other') or stroke['paint'],16),volume,stroke['pressure'],file=out)
def closing_move():
    """Subpixel crops of the hero camera, shared by the film and Blender."""
    cfg=Path('finish.json')
    opts=json.loads(cfg.read_text()) if cfg.exists() else {}
    corners=json.loads((ROOT/'hero.json').read_text())['face']
    uv_to_screen=np.linalg.inv(np.r_[project(corners),1].reshape(3,3))
    def anchor(name,default):
        u,v=opts.get(name,default)
        if not (0<=u<=1 and 0<=v<=1):raise ValueError(name)
        pos=uv_to_screen @ [u,v,1]
        return pos[:2]/pos[2]
    detail=anchor('detail',[.39,.47])
    finish=anchor('finish',[.56,.50])
    peak=opts.get('peak_zoom',4.20)
    end=opts.get('end_zoom',2.95)
    if not (1<end<=peak<=7):raise ValueError('Check finish.json magnification')
    def ease(t):
        s=min(1.,max(0.,t))
        return s*s*s*(10+s*(6*s-15))
    size=np.array([540.,960.])
    with open('closing.txt','w') as f:
        for frame in range(330):
            push=ease(frame/201)
            drift=ease((frame-132)/176)
            settle=ease((frame-183)/125)
            z=math.exp(math.log(peak)*push+math.log(end/peak)*settle)
            aim=detail+(finish-detail)*drift
            center=size+(aim-size)*push
            center=np.clip(center,size/z,2*size-size/z)
            print(frame+1380,*center,z,file=f)

def schedule(mode):
    closing_move()
    marks=[json.loads(line) for line in Path('marks.jsonl').read_text().splitlines()]
    n=len(marks)
    moves=[]
    photos=[]
    count=0
    if mode=='clean':
        macro={}
    else:
        times=json.loads(Path('cuts.json').read_text())
        keys=json.loads(Path('macros.json').read_text())
        macro={};first=0
        for j,(key,(a,b,*_)) in enumerate(zip(keys,times)):
            macro[key]=(first,b-a)
            first+=b-a
    def shot(end,frames,lens):
        nonlocal count
        if count==end:
            photos.append((lens,count,frames,-1));return
        # Photograph complete pulls. Spend more time on the broad, long strokes.
        lengths=[]
        for m in marks[count:end]:
            p=m['path']
            l=sum(math.dist(a[:2],b[:2]) for a,b in zip(p,p[1:]))
            lengths.append(1+min(2.1,l/215))
        num=min(len(lengths),max(1,round(frames/3)))
        t=np.cumsum(lengths)
        ids=np.unique(np.searchsorted(t,np.linspace(0,t[-1],num+1)[1:],'left')+1+count)
        bounds=np.rint(np.linspace(0,frames,len(ids)+1)).astype(int)
        for i,stop in enumerate(ids):
            photos.append((lens,int(stop),int(bounds[i+1]-bounds[i]),-1))
        count=end
    shot(0,14,0)
    # Give each distinct phase a minimum dwell and longer wet strokes more screen time.
    breaks=sorted(macro) if macro else [round(n*q) for q in [.06,.18,.32,.55,.68,.81,.91]]
    if not macro:breaks=sorted(set([k for k in breaks if 0<k<n]+[n]))
    elif not breaks or breaks[-1]<n-1:breaks.append(n)
    else:assert breaks[-1] in macro or breaks[-1]==n
    free=1345-14-sum(duration for _,duration in macro.values())
    weights=[(k-p)**.76+5 for p,k in zip([0]+breaks,breaks)]
    timing=np.diff(np.rint(np.r_[0,np.cumsum(weights)]*free/sum(weights))).astype(int)
    for j,(k,frames) in enumerate(zip(breaks,timing)):
        shot(k,int(frames),int(j in (2,4,5,6)))
        if k in macro:
            start,duration=macro[k]
            moves.append((sum(e[2] for e in photos),duration,count))
            photos.append((2,count,duration,start))
            count+=1
    assert count==n
    shot(n,1710-sum(r[2] for r in photos),0)
    assert all(q[2]>0 for q in photos)
    assert sum(q[2] for q in photos)==1710
    assert all(a[1]<=b[1] for a,b in zip(photos,photos[1:]))
    with open('exposures.txt','w') as f:
        print(n,file=f)
        for r in photos: print(*r,file=f)
    Path('inserts.json').write_text(json.dumps(moves))
    print('Frames',sum(row[2] for row in photos),'exposures',len(photos)-len(moves),'inserts',moves)
if __name__=='__main__':
    schedule(sys.argv[1]);pack()
