"""Phone-format 3D oil study. Overlays use recorded geometry and oil inventory."""
import argparse
from pathlib import Path
import subprocess as sp
from PIL import Image,ImageDraw
import numpy as np
from practice.movie import W,H,FPS,page,tag,label,clip,ease,WHITE,MINT,GOLD,RULE,FAINT
from atelier.movie import art,soundtrack
from .camera import section,overlaps,shots
from .metrics import depth,cross
from .audit import record

def strip(root,stem):
    p=root/stem
    levels=[s[0][2] for s in shots(p.with_suffix('.scene'))]
    peak=max(1,max(levels))
    keys=p.with_suffix('.cam').read_text().splitlines()
    for i,raw in enumerate(clip(p.with_suffix('.mp4'))):
        n=int(levels[int(keys[i].split()[0])])
        yield i,raw,n,(n/peak)**.45

def diagram(root):
    left,right=[section(root/f'point-{k}.scene') for k in ('old','new')]
    plate=page()
    tag(plate,'05 A    /    PACKING')
    label(plate,40,122,'Inside the ferrule',56,WHITE,'s')
    label(plate,41,209,'A cross section of the fine liner, at the clamp.',33,FAINT)
    label(plate,41,254,'Both views use the same physical scale.',33,FAINT)
    for x,word,k,r in [(228,'PREVIOUS',GOLD,left),(636,'PACKED',MINT,right)]:
        label(plate,x,358,word,25,k,'m','m')
        label(plate,x,786,f'{len(r)} roots',40,WHITE,'b','m')
        label(plate,x,846,f'{overlaps(r)} overlapping pairs',25,k,'r','m')
    ImageDraw.Draw(plate).line((40,920,824,920),RULE,2)
    label(plate,41,985,'Every new hair gets its own diameter and taper.',31)
    label(plate,41,1042,'Moving hairs can still overlap under load.',30,FAINT)
    for i in range(139):
        im=plate.copy()
        for x,col,v in [(228,'#FFB860',left),(636,'#86DEC7',right)]:
            scale=670
            layer=Image.new('RGB',(740,740),'#11272f')
            d=ImageDraw.Draw(layer)
            d.ellipse((119,161,621,579),outline='#627d80',width=4)
            for j,(u,w,r) in enumerate(v):
                k=ease((i-(0 if x==228 else 19)-j*1.98)/13)
                if not k:continue
                a,b=370+2*u*scale,370+2*w*scale
                R=r*2*scale*k
                d.ellipse((a-R,b-R,a+R,b+R),fill=('#69432d' if x==228 else '#26655f'),outline=col,width=4)
            im.paste(layer.resize((370,370),Image.Resampling.LANCZOS),(x-185,380))
        yield im,0

def comparison(root):
    for a,b in zip(strip(root,'blue-old'),strip(root,'blue-new')):
        im=page()
        tag(im,'05 B    /    SAME GESTURE')
        label(im,40,112,'The round brush',49,WHITE,'s')
        for (_,raw,n,_),y,t,col in [(a,208,'18 hairs',GOLD),(b,675,'276 hairs',MINT)]:
            label(im,40,y-32,t,27,col,'m')
            label(im,824,y-32,f'{n} touching',26,WHITE,'m','r')
            im.paste(raw.crop((0,243,W,635)),(0,y))
        label(im,40,1110,'Same path and pressure command. Watch the lower edge.',29)
        yield im,b[-1]

def profile(root):
    flat=root/'flat-new'
    v=cross(flat)
    d,p=depth(flat)
    middle=p[p['x']==500*d]
    row=np.zeros(20*4*d)
    y=middle['y']-500*d+len(row)//2
    ok=(y>=0)&(y<len(row))
    row[y[ok]]=middle['h'][ok]
    im=page();tag(im,'05 E    /    MEASUREMENT')
    label(im,40,123,'How high are the ridges?',53,WHITE,'s')
    label(im,41,204,'Oil thickness across the center of the stroke',32,FAINT)
    cap=200
    pen=ImageDraw.Draw(im)
    for level in (0,100,200):
        yy=570-level*1.38
        pen.line((52,yy,812,yy),RULE,2)
        label(im,52,yy-21,f'{level} µm',21,FAINT,'m')
    label(im,50,607,'−10 mm',22,FAINT,'m')
    label(im,432,607,'0',22,FAINT,'m','m')
    label(im,813,607,'+10 mm',22,FAINT,'m','r')
    label(im,41,711,'Wet simulation',35,WHITE,'b')
    label(im,820,711,f'{v["relief"]:.0f} µm',42,MINT,'m','r')
    label(im,41,765,'Mean peak-to-valley range in 2 mm windows',28,FAINT)
    label(im,41,854,'Published oil paint',35,WHITE,'b')
    label(im,820,854,'59 ± 6 µm',39,GOLD,'m','r')
    label(im,41,907,'Reported Rz  /  Ranquet et al. (2023), Fig. 3b',28,FAINT)
    pen.line((41,958,823,958),RULE,2)
    label(im,40,1018,'The lab used a longer stroke on paper.',31)
    label(im,40,1071,'Surface and measurement methods differ.',30,FAINT)
    pts=[(52+760*j/(len(row)-1),570-1.38*min(h,cap)) for j,h in enumerate(row)]
    for i in range(159):
        out=im.copy()
        n=max(2,int(ease(i/65)*len(pts)))
        draw=ImageDraw.Draw(out)
        draw.polygon([*pts[:n],(pts[n-1][0],570),(52,570)],fill='#23514f')
        draw.line(pts[:n],fill=MINT,width=2)
        yield out,0

def sequence(root,dest):
    dest.mkdir(parents=True,exist_ok=True)
    for i,raw,n,a in strip(root,'filbert-new'):
        im=page();tag(im,'05    /    OIL ON LINEN')
        im.paste(raw.crop((0,37,W,800)),(0,92))
        label(im,40,925,'Inside an oil brush',64,WHITE,'s')
        label(im,41,1018,'1,260 filaments in a two-color filbert',36,WHITE)
        label(im,41,1082,'3D REPLAY    /    175 ms FROM PRESS TO LIFT',23,MINT,'m')
        yield im,a
    yield from diagram(root)
    for i,raw,n,a in strip(root,'wide-new'):
        t='Each hair bends along 24 connected segments.' if i<53 else 'Pressure bends the tuft. It springs back on lift.'
        yield art(raw,'05 B    /    MOTION','From clamp to tip',t),a
    yield from comparison(root)
    wet=record(root/'wet-new')
    baseline=record(root/'unbound-new')
    for i,raw,n,a in strip(root,'wet-new'):
        im=art(raw,'05 C    /    WET HAIRS','Oil moves between hairs',
               'Liquid bridges pull neighboring strands together.' if i<65 else 'Oil flows toward the less loaded side of a pair.')
        panel=Image.new('RGB',(784,124),'#132c35')
        label(panel,20,34,'TOTAL OIL EXCHANGED BETWEEN HAIRS',22,FAINT,'m')
        label(panel,20,85,'OFF   %.2f µL'%baseline['exchanged_uL'],30,GOLD,'m')
        label(panel,758,85,'ON   %.2f µL'%wet['exchanged_uL'],30,MINT,'m','r')
        im.paste(panel,(40,876))
        yield im,a
    for i,raw,n,a in strip(root,'point-new'):
        t='Each tip lays down paint at its own width.' if i<72 else 'The gaps between hairs survive in the stroke.'
        yield art(raw,'05 D    /    FINE LINER','A line made of lines',t),a
    for i,raw,n,a in strip(root,'flat-new'):
        t='15 mm flat    /    20 mm per second    /    1,616 hairs' if i<70 else 'The brush travels 5 mm across primed linen.'
        yield art(raw,'05 E    /    FLAT BRUSH','A blue oil swatch',t),a
    yield from profile(root)
    for i,raw,n,a in strip(root,'Poppies'):
        t='Three brushes share one wet canvas.' if i<93 else 'The filbert carries red and gold into each petal.' if i<237 else 'A small round brush picks out the centers.'
        yield art(raw,'STUDIO    /    57 STROKES','Poppies',t),a
    for _ in range(84):
        yield art(raw,'MOBICAT PAINT    /    05','Poppies','CPU simulation    /    1,000 steps per simulated second'),0

def movie(root,dest):
    levels=[]
    with sp.Popen(['ffmpeg','-y','-v','error','-nostdin','-f','rawvideo','-s',f'{W}x{H}',
                   '-r',str(FPS),'-pix_fmt','rgb24','-i','-','-threads','6','-c:v','libx264',
                   '-crf','16','-preset','veryfast','-pix_fmt','yuv420p',root/'silent.mp4'],
                   stdin=sp.PIPE) as p:
        for i,(frame,sound) in enumerate(sequence(root,dest)):
            if i%120==0:print(i,flush=True)
            p.stdin.write(frame.tobytes())
            levels.append(sound)
        p.stdin.close()
        if p.wait():raise RuntimeError('Encoding failed')
    soundtrack(root,levels)
    ins=['ffmpeg','-v','error','-y','-nostdin','-i',root/'silent.mp4','-i',root/'sound.wav']
    opts=['-ar','44100','-c:a','aac','-b:a','128k','-movflags','+faststart']
    sp.run(ins+['-c:v','copy']+opts+[dest/'Inside-an-Oil-Brush.mp4'],check=True)
    sp.run(ins+['-vf','scale=648:864:flags=lanczos','-c:v','libx264','-threads','6',
                 '-profile:v','baseline','-level','3.1','-crf','21','-preset','fast',
                 '-maxrate','2.2M','-bufsize','4M','-g','48']+opts+[dest/'Brush-Mobile.mp4'],check=True)

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('root',type=Path)
    p.add_argument('dest',type=Path)
    args=p.parse_args()
    movie(args.root,args.dest)
