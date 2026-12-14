"""Check frame deltas, portable viewer data, CPU orbit and brush positions."""
import base64
from io import BytesIO
import json
from pathlib import Path
import subprocess
import tempfile
import numpy as np
from PIL import Image
from artist import Studio
from spatial import capture,poses

def verify(path):
    text=path.read_text().split('packed]=',1)[1].split(';',1)[0]
    size,count,frames,atlases,packed=json.loads(text)
    stream=base64.b64decode(packed)
    offset=0
    sizes=[]
    for atlas in atlases:
        with Image.open(BytesIO(base64.b64decode(atlas))) as img:
            img.load()
            assert 'A' in img.getbands()
            sizes.append(img.size)
    touched=set()
    for index,(meta,head) in enumerate(frames):
        page,start,x,y,l,t,w,h,at=meta
        assert 0<=page<len(sizes) and start<=index
        if start==index:assert (l,t,w,h)==(0,0,size,size)
        if w*h:
            assert x+w<=sizes[page][0] and y+h<=sizes[page][1]
            assert l+w<=size and t+h<=size
        assert offset==at
        if head[2]:touched.add(int(head[0]))
        offset+=int(head[3])*59
    assert offset==len(stream)
    return count,len(touched),len(frames)

if __name__=='__main__':
    with tempfile.TemporaryDirectory() as tmp,Studio(240) as s:
        d=Path(tmp)
        s.tool('blue',75,'filbert','hog')
        s.dip('125a91',2)
        s.stroke([(75,450,0),(430,650,1),(810,450,0)])
        s.dip('eb9348',1)
        s.stroke([(615,340,0),(472,513,.9),(350,432,0)])
        capture(s.project,d/'test.scene',1,still=d/'test.ppm')
        a=np.array(list(poses(d/'test.scene')))
        assert set(a[:,1])=={0,1,2} and set(a[a[:,2]>0,0])=={1,2}
        assert Image.open(d/'test.ppm').tobytes()==s.observe().tobytes()
        s.spatial(d/'orbit.html',speed=1)
        assert verify(d/'orbit.html')==(2,2,len(a))
        s.spatial(d/'orbit.mp4',width=256,speed=1,closeups=[(1,1,290,12,45)])
        result=subprocess.check_output(['ffprobe','-v','error','-select_streams','v','-show_entries',
                         'stream=nb_frames','-of','csv=p=0',d/'orbit.mp4'])
        assert int(result)==len(a)
        print('3D replay, fiber contact, portable frames and orbit video passed')
