"""Vertical contact film. Fixed physical cameras, slow-motion source frames."""
import sys
import os
import json
import subprocess as sp
from pathlib import Path
from functools import lru_cache

from PIL import Image,ImageDraw,ImageFont
import numpy as np
from scipy.io.wavfile import write
from scipy.signal import butter,sosfilt

source=Path(sys.argv[1])
dest=Path(sys.argv[2])
dest.mkdir(exist_ok=True,parents=True)
root=Path(os.getenv('MOBICAT_FONTS','/usr/share/fonts/truetype/artifacts'))
fps=24
W,H=720,1280
honey='#ffce75'
ivory='#fff8e9'
dark='#091a24'
shots=[('gold',120,'Oil in motion','Yellow meets wet blue.'),
       ('furrow',110,'An empty brush','These grooves come from moving oil.'),
       ('pull',120,'A second brush','Watch it carry the red paint.'),
       ('steel',110,'The palette knife','A rigid edge scrapes three wet strokes.'),
       ('lift',106,'Lifting away','Tiny bridges stretch and break.'),
       ('lantern',110,'After Rain','A single lantern highlight.'),
       ('compare',91,'The same gesture',''),
       ('full',85,'After Rain','')]
total=sum(t[1] for t in shots)


@lru_cache(None)
def font(size,mode):
    p=root/{'title':'playfair-display/PlayfairDisplay_400Regular_Italic.ttf','label':'inter/Inter_700Bold.ttf',
            'normal':'inter/Inter_400Regular.ttf'}[mode]
    return ImageFont.truetype(str(p) if p.exists() else 'DejaVuSans.ttf',size)


def label(d,x,y,text,size=27,mode='normal',color=ivory,stroke=1):
    d.text((x+1,y+2),text,font=font(size,mode),fill='#071119',anchor='mm',stroke_width=stroke+1)
    d.text((x,y),text,font=font(size,mode),fill=color,anchor='mm',stroke_width=stroke,stroke_fill='#091a24')


def proof():
    image=Image.new('RGB',(W,H),dark)
    d=ImageDraw.Draw(image)
    label(d,360,115,'The same gesture',48,'title')
    for i,(tag,caption) in enumerate([('old','Original simulation'),('new','New simulation')]):
        y=200+i*456
        detail=Image.open(source/(tag+'-close.png')).transpose(Image.Transpose.ROTATE_90)
        detail=detail.crop((0,260,715,710)).resize((672,423),Image.Resampling.LANCZOS)
        image.paste(detail,(24,y))
        label(d,360,y+43,caption,25,'label',ivory,2)
    label(d,360,1136,'Same load, motion and lighting',22,'normal',honey)
    return image


def finish():
    im=Image.new('RGB',(W,H),dark)
    d=ImageDraw.Draw(im)
    label(d,360,165,'After Rain',66,'title')
    label(d,360,248,'790 strokes   /   5 refined at the lantern',25)
    painting=Image.open(source/'full/hybrid.png').resize((700,700),Image.Resampling.LANCZOS)
    im.paste(painting,(10,309))
    label(d,360,1080,'MOBICAT PAINT     /     STUDY 14',21,'label',honey)
    return im


def frames(name,count,title,sub):
    if name in ('compare','full'):
        pic=proof() if name=='compare' else finish()
        for _ in range(count):yield pic
        return
    stats=json.loads((source/name/'stats.json').read_text())
    F=stats['frame_count']
    for i in range(count):
        idx=min(i,F-1)
        if name=='lift':
            # Slow the last 24 steps to inspect neck rupture.
            idx=int(np.interp(i,[0,24,79,94],[88,118,136,148]))
        im=Image.open(source/name/f'{idx:03d}.jpg').convert('RGB')
        d=ImageDraw.Draw(im)
        label(d,360,110,title,50,'title',ivory,2)
        label(d,360,176,sub,26,'normal',ivory,2)
        if name=='lift' and i>20:
            d.line((65,1043,160,1043),fill='white',width=4)
            label(d,114,1075,'200 µm',22,'label')
        if name=='gold':
            label(d,360,1082,'SIMULATED OIL   /   SLOW MOTION',19,'label',honey)
        yield im


def sound():
    sr=48000
    rng=np.random.default_rng(143)
    x=np.zeros((total*sr//fps,2))
    def noise(n,lo,hi):
        r=sosfilt(butter(2,[lo,hi],btype='bandpass',fs=sr,output='sos'),rng.normal(size=n))
        return r/max(1.e-9,np.std(r))
    for channel in range(2):
        x[:,channel]=noise(len(x),70,540)*.003
    pos=0
    for j,(name,length,_,_) in enumerate(shots):
        a=pos*sr//fps;pos+=length
        b=pos*sr//fps
        t=np.arange(b-a)/sr
        env=np.clip((t-.12)*5,0,1)*np.clip((t[-1]-.68-t)*2.8,0,1)
        if j<6:
            brush=noise(len(t),240,1350)*.022+noise(len(t),1300,4600)*.009
            if name=='steel':brush+=noise(len(t),2600,5100)*.017
            if name=='lift':brush*=.38
            x[a:b]+=((1+.17*noise(len(t),1,8))*brush*env)[:,None]
        notes=[(50,57,65,69),(46,53,62,65),(48,55,64,67),(45,52,60,64),
               (46,53,62,69),(43,50,58,65),(48,55,62,64),(50,57,65,69)][j]
        for r,note in enumerate(notes):
            start=a+int(sr*(r*.19+r*r*.03))
            end=min(len(x),start+6*sr)
            time=np.arange(end-start)/sr
            freq=440*2**((note-69)/12)
            for ch in range(2):
                phase=2*np.pi*(freq+ch*.13)*time
                x[start:end,ch]+=.035*np.minimum(1,time*14)*np.exp(-time*.76)*(np.sin(phase)+.18*np.sin(2.004*phase))
    tt=np.arange(len(x))/sr
    x*=np.minimum(1,np.minimum(tt*4,(tt[-1]-tt)*.95))[:,None]
    write(source/'studio.wav',sr,np.int16(31600*np.tanh(2.4*x)))


if __name__=='__main__':
    sound()
    target=dest/'Mobicat-Oil-14.mp4'
    cmd=['ffmpeg','-v','error','-nostdin','-y','-f','rawvideo','-s','720x1280','-pix_fmt','rgb24','-r',str(fps),'-i','-',
         '-i',str(source/'studio.wav'),'-vf','scale=out_color_matrix=bt709,format=yuv420p','-c:v','libx264',
         '-preset','fast','-crf','17','-threads','4','-g','48','-c:a','aac','-b:a','128k','-color_primaries','bt709',
         '-color_trc','bt709','-colorspace','bt709','-movflags','+faststart',str(target)]
    with sp.Popen(cmd,stdin=sp.PIPE) as proc:
        for shot in shots:
            for im in frames(*shot):proc.stdin.write(im.tobytes())
        proc.stdin.close()
        if proc.wait():raise RuntimeError('Failed to encode')
    sp.run(['ffmpeg','-v','error','-y','-i',str(target),'-vf','scale=432:768:flags=lanczos','-c:v','libx264','-threads','4',
            '-preset','fast','-profile:v','main','-level','3.1','-crf','20','-maxrate','1100k','-bufsize','1800k',
            '-c:a','copy','-movflags','+faststart',str(dest/'Mobicat-Oil-14-Mobile.mp4')],check=True)
