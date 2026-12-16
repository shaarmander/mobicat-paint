"""Re-cut the finished 24 fps master, preserving the whole final camera move."""
import json,subprocess as sp,sys
from pathlib import Path
import numpy as np
clean = 'clean' in sys.argv[1:]
src=Path('Amberlight-Clean.mp4' if clean else 'Amberlight.mp4')
dst=Path('Amberlight-Clean-Short.mp4' if clean else 'Amberlight-First-Light.mp4')
inserts=json.loads(src.with_suffix('.inserts.json').read_text())
marks=list(map(json.loads,Path('marks.jsonl').read_text().splitlines()))
if clean:
    # Open on finished detail for a brush-free film.
    assert not inserts
    hook=list(range(1552,1600))
    key=None
    cue=[]
else:
    assert len(inserts)==8
    # Open on the catchlight. The same shot is left out of the chronological sequence.
    glint,= (row for row in inserts if marks[row[2]]['shot']=='glint')
    a,n,key=glint
    hook=list(range(a+5,a+53))
    cue=[[0,len(hook),key]]
# Distribute the remaining time over the held photos. Keep the rhythm of the
# original and keep each brush insert contiguous to avoid a pulsing brush tip.
stills=636-len(hook)-36*max(0,len(inserts)-1)
length=1345-sum(r[1] for r in inserts)
ids=[];end=used=0
for start,duration,index in inserts+[[1345,0,None]]:
    span=start-end
    k=round(stills*(used+span)/length)-round(stills*used/length)
    ids.extend(np.linspace(end,start-1,k).round().astype(int).tolist())
    if index is not None and index!=key:
        cue.append([len(hook)+len(ids),36,index])
        first=start+(duration-36)//2
        ids.extend(range(first,first+36))
    used+=span
    end=start+duration
ids.extend(range(1356,1710))
assert len(ids)+len(hook)==990 and all(a<b for a,b in zip(ids,ids[1:]))
Path('short-inserts.json').write_text(json.dumps(cue))
Path('short-frames.json').write_text(json.dumps(hook+ids))
sp.run([sys.executable,'../studio/easel/midnight.py','short'],check=True)
# One pass over the main feed and a second decoder for the opening insert.
def select_tree(indices):
    # Balanced expression to stay under the libavfilter recursion limit.
    if indices[-1]-indices[0]==len(indices)-1:
        return 'between(n,%d,%d)'%(indices[0],indices[-1])
    k=len(indices)//2
    return f'({select_tree(indices[:k])}+{select_tree(indices[k:])})'
sel=select_tree(ids)
filt=(f'[0:v]trim=end_frame={len(hook)},setpts=PTS-STARTPTS[h];'
      f"[1:v]select='{sel}',setpts=N/(24*TB)[m];[h][m]concat=n=2:v=1:a=0[v]")
def ff(*args):return sp.check_output(['ffmpeg','-nostdin','-y','-v','error','-xerror',*map(str,args)])
ff('-ss',hook[0]/24,'-threads',2,'-i',src,'-threads',3,'-i',src,'-i','short.wav','-filter_complex_threads',2,
   '-filter_complex',filt,'-map','[v]','-map','2:a','-r',24,'-c:v','libx264','-threads',5,
   '-pix_fmt','yuv420p','-preset','veryfast','-crf',15,'-colorspace','bt709','-color_trc','bt709',
   '-color_primaries','bt709','-g',48,'-c:a','aac','-b:a','192k','-movflags','+faststart',dst)
v,a=json.loads(sp.check_output(['ffprobe','-v','error','-show_streams','-of','json',dst]))['streams']
assert (v['width'],v['height'],int(v['nb_frames']))==(1080,1920,990)
assert all(abs(float(s['duration'])-41.25)<.04 for s in [v,a])
def preview(path):
    buf=ff('-threads',3,'-i',path,'-map','0:v','-vf','scale=54:96:flags=area','-f','rawvideo',
           '-pix_fmt','gray','-','-map','0:a','-f','null','-')
    return np.frombuffer(buf,'u1').reshape((-1,96,54)).astype('f')
orig=preview(src)[hook+ids]
edit=preview(dst)
assert len(edit)==990 and edit.std((1,2)).min()>5
assert abs(orig-edit).mean((1,2)).max()<2
print('Verified all frames and decoded both streams',dst)
