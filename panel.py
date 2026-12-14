"""Optional brush-aligned side view, with a live count of elements in contact."""
import math
from functools import lru_cache
import numpy as np
from PIL import Image, ImageDraw, ImageFont

@lru_cache(maxsize=24)
def font(size):
    try:
        return ImageFont.truetype('DejaVuSans.ttf',size)
    except OSError:
        return ImageFont.load_default(size)

def panel(image, tool, header, fibers, strokes):
    num,phase,active,count,width,x,y,z,ax,ay,az,cr,sr,pressure,total=header
    n=image.width
    bg='#0b202b'
    cyan='#86ebce'
    result=Image.new('RGB',(n,n+n//4),bg)
    result.paste(image)
    area=Image.new('RGB',(1000,250),bg)
    d=ImageDraw.Draw(area)
    if count:
        # Camera tracks the brush heading. Fit its depth to this close-up.
        a=math.atan2(-ay,-ax)+.43
        u=np.array([-math.sin(a),math.cos(a),0])
        xyz=fibers[:,:27].reshape(-1,9,3)
        size=148/max(1,np.linalg.norm(xyz[:,0]-xyz[:,-1],axis=1).max(),width)
        xy=np.stack([135+((xyz-[x,y,z])@u)*size,202-xyz[:,:,2]*size],axis=-1)
        if phase==2:
            xy[:,:,1]+=176-xy[:,:,1].max()
        d.line([24,203,250,203],'#9fb7b5',2)
        colors=np.clip(fibers[:,27:30]*.75+50,0,255).astype('uint8').tolist()
        for i,chain in enumerate(xy.round().astype(int).tolist()):
            d.line(list(map(tuple,chain)),('#bc783e','#efb567','#fad392')[i%3],2)
            d.line(list(map(tuple,chain[5:])),tuple(colors[i]),2)
        l=xy[:,0,0].min()-3
        r=xy[:,0,0].max()+3
        base=max(1,xy[:,0,1].max())
        d.rectangle((l,0,r,base),fill='#78949e')
        d.rectangle((l+.17*(r-l),0,l+.44*(r-l),base),fill='#c2d0c9')
    if phase:
        title=f'{tool.head.capitalize()}  /  {tool.material}'
        status='Travel' if phase==2 else 'Contact' if active else 'Lifted'
        unit='fibers' if count else 'cells'
        d.text((290,60),title,'#fff1d2',font(48))
        d.text((290,139),f'{status}     {int(active)} / {int(total)} {unit}',cyan,font(30))
        d.rectangle((290,200,954,209),fill='#274550')
        if active:d.rectangle((290,200,290+664*active/total,209),fill=cyan)
    else:
        d.text((42,93),'Mobicat Paint','#fff1d2',font(52))
    d.text((290,16),f'STROKE   {int(num)} / {strokes}','#ffbb66',font(28))
    result.paste(area.resize((n,n//4),Image.Resampling.LANCZOS),(0,n))
    return result
