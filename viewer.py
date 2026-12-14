"""Pack a spatial replay as a self-contained, offline WebGL viewer."""
from base64 import b64encode
from pathlib import Path
from io import BytesIO
from PIL import Image
import json
import numpy as np
import struct

def build(source,dest):
    chunks=[]
    frames=[]
    stream=bytearray()
    def flush():
        buf=BytesIO()
        sheet.crop((0,0,2048,y+row)).save(buf,'WEBP',quality=92,method=3)
        chunks.append(b64encode(buf.getvalue()).decode())
    with open(source,'rb') as fp:
        magic,n,total=struct.unpack('=4sII',fp.read(12))
        if magic!=b'MPC2' or not 128<=n<=2048:raise ValueError('Bad spatial stream')
        board=Image.new('RGBA',(n,n))
        while raw:=fp.read(60):
            head=list(struct.unpack('=15f',raw))
            count=int(head[3])
            hair=np.frombuffer(fp.read(132*count),np.float32).reshape(count,33)
            l,t,w,h=struct.unpack('=4i',fp.read(16))
            if w*h:
                patch=np.frombuffer(fp.read(w*h*8),np.uint8).reshape(h,w,8)
                tile=Image.fromarray(patch[:,:,:3])
                # WebP alpha stores height in 193 levels. Avoid zero alpha,
                # which would discard color when decoded by a browser.
                z=patch[:,:,4:].copy().view('<f4')[:,:,0]
                tile.putalpha(Image.fromarray(np.rint(63+(z+.05)*256).astype('uint8')))
                board.paste(tile,(l,t))
            if not frames or len(frames)-start>=100 or (w*h and y+row+h>3850):
                if frames:flush()
                sheet=Image.new('RGBA',(2048,4096))
                l,t,w,h=0,0,n,n
                x,y,row=0,0,0
                start=len(frames)
                tile=board
            if x+w>2048:x=0;y+=row;row=0
            if w*h:sheet.paste(tile,(x,y))
            data=[len(chunks),start,x,y,l,t,w,h,len(stream)]
            x+=w;row=max(row,h)
            if count:
                take=min(80,count)
                sample=hair[np.linspace(0,count-1,take).round().astype(int)]
                xyz=sample[:,:27].reshape(take,9,3)
                center=xyz[:,-1,:].mean(0)
                head[3]=take
                head.extend(center.tolist())
                stream.extend(np.clip(np.rint((xyz-head[5:8])*32),-32768,32767).astype('<i2').tobytes())
                stream.extend(np.clip(sample[:,27:30],0,255).astype('uint8').tobytes())
                stream.extend(np.rint(sample[:,31:33]*255).clip(0,255).astype('uint8').tobytes())
            frames.append([data,[round(f,5) for f in head]])
        flush()
    page=Path(__file__).with_name('viewer.html').read_text()
    packed=json.dumps([n,total,frames,chunks,b64encode(stream).decode()],separators=(',',':'))
    with open(dest,'x',encoding='utf-8') as out:out.write(page.replace('/*DATA*/null',packed))
if __name__=='__main__':
    import sys
    build(*sys.argv[1:])
