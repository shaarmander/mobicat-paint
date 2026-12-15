"""Build the phone-format contact study from live macro renders."""
import json
import os
import subprocess as sp
import sys
from functools import lru_cache
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy.io.wavfile import write
from scipy.signal import butter,sosfilt

folder = Path(sys.argv[1])
dest = Path(sys.argv[2])
dest.mkdir(exist_ok=True,parents=True)
W,H=720,1280
FPS=24
navy='#0b1f29'
gold='#ffc971'
ivory='#fff8e8'
fonts=Path(os.environ.get('MOBICAT_FONTS','/usr/share/fonts/truetype/artifacts'))

@lru_cache(None)
def font(size,style):
    path=fonts/('playfair-display/PlayfairDisplay_400Regular_Italic.ttf' if style=='title' else
                'inter/Inter_700Bold.ttf' if style=='bold' else 'inter/Inter_400Regular.ttf')
    return ImageFont.truetype(str(path) if path.exists() else 'DejaVuSans.ttf',size)

def txt(d,x,y,s,size=28,color=ivory,style='text',anchor='mm'):
    d.text((x,y),s,font=font(size,style),fill=color,anchor=anchor)

@lru_cache(None)
def data(name):
    return json.loads((folder/name/'data.json').read_text())

def frame(name,n):
    return Image.open(folder/name/f'{min(n,data(name)["frames"]-1):03d}.jpg').convert('RGB')

@lru_cache(None)
def mask(bottom):
    y=np.arange(H)
    a=np.clip((340-y)/154,0,1)*.88
    if bottom:
        a=np.maximum(a,np.clip((y-825)/196,0,1)*.91)
    grad=Image.new('RGBA',(W,H),navy)
    grad.putalpha(Image.fromarray(np.uint8(a*255)[:,None]).resize((W,H)))
    return grad

def title(d,t,sub):
    txt(d,360,112,t,53,ivory,'title')
    txt(d,360,181,sub,25)

def overlay(im,bottom=False):
    g=mask(bottom)
    im.paste(g,(0,0),g)
    return ImageDraw.Draw(im)

def single(name,i):
    im=frame(name,i)
    d=overlay(im,True)
    if name=='mix':
        title(d,'How oil paint moves','A loaded brush meets wet blue paint.')
        if i>=91:
            txt(d,360,1000,'Yellow and blue mix as the brush moves.',26)
    elif name=='push':
        title(d,'Just push the paint','No paint added or picked up.')
        # Live section at cell x=223. The film thickness is independent of bow.
        y=620
        for x in (14,653):
            d.line((x,y,x+53,y),fill=ivory,width=3)
        d.line((100,1010,620,1010),fill='#78898e',width=2)
        txt(d,360,870,'OIL THICKNESS ACROSS THE STROKE',21,gold,'bold')
        values=section[min(i,len(section)-1)]
        pts=[(100+j*4,1010-.728*(float(a)-100)) for j,a in enumerate(values)]
        d.line(pts,fill=ivory,width=4,joint='curve')
        txt(d,360,1110,'The flat film starts at 100 µm.',24)
    elif name=='carry':
        title(d,'One continuous stroke','The brush starts clean.')
        if i>48:
            txt(d,360,1000,'Each hair carries its own mix.',30,ivory,'bold')
        if i>109:
            txt(d,360,1070,'MOBICAT PAINT     /     OIL STUDY  13',18,gold,'bold')
    return im

def paired(names,i):
    im=Image.new('RGB',(W,H),navy)
    speed=names[0]=='slow'
    for j,n in enumerate(names):
        panel=frame(n,i).crop((180,0,540,H))
        im.paste(panel,(360*j,0))
    d=overlay(im,True)
    title(d,'Speed' if speed else 'Pressure','Same path, shown at matched progress.' if speed else 'Same speed and starting load.')
    d.line((360,262,360,985),fill='#eee8db',width=2)
    for j,n in enumerate(names):
        label=['25 mm/s','250 mm/s'][j] if speed else ['Light','Firm'][j]
        txt(d,180+360*j,1013,label,31,ivory,'bold')
        if i>78:
            txt(d,180+360*j,1065,'%.3f µL'%data(n)['net'],29,gold)
    if i>78:
        txt(d,360,1122,'Oil left on the canvas',21)
    return im

shots=[('mix',132),('push',142),(('light','heavy'),124),(('slow','fast'),124),('carry',156)]
N=sum(n for _,n in shots)
section=np.load(folder/'push/section.npy')
# Procedural foley. This is a synthetic soundtrack, not a recorded brush.
rate=48000
rng=np.random.default_rng(13)
def band(size,lo,hi):
    a=sosfilt(butter(2,[lo,hi],btype='bandpass',fs=rate,output='sos'),rng.standard_normal(size))
    return a/max(1.e-8,np.std(a))

def sound():
    count=N*rate//FPS
    x=np.zeros((count,2))
    t=np.arange(count)/rate
    start=0
    for j,(name,n) in enumerate(shots):
        a=start*rate//FPS
        b=(start+n)*rate//FPS
        u=t[a:b]-start/FPS
        track=name if isinstance(name,str) else name[0]
        stroke=(data(track)['frames']-10)/FPS
        env=np.clip((u-.04)/.3,0,1)*np.clip((stroke-u)/.32,0,1)
        friction=band(b-a,220,1350)*.028+band(b-a,1300,5000)*.014
        touch=band(b-a,100,350)*.04*np.exp(-((u-.19)/.095)**2)
        f=friction*env*(1+.18*band(b-a,2,14))+touch
        for k in range(2):
            x[a:b,k]+=f*(.87+.09*k)+.005*band(b-a,160,1400)
            for h,freq in enumerate([(146.83,220,329.63),(130.81,196,293.66),(110,164.81,246.94),(98,146.83,220),(146.83,220,293.66)][j]):
                x[a:b,k]+=.026*np.sin(2*np.pi*u*(freq+.11*k))*np.sin(np.pi*u/(n/FPS))**2
        start+=n
    x*=np.minimum(1,np.minimum(t/.15,(N/FPS-t)/1.1))[:,None]
    write(folder/'oil.wav',rate,np.int16(31000*np.tanh(x*2.1)))

sound()
file=dest/'Mobicat-Oil-13.mp4'
cmd=['ffmpeg','-v','error','-nostdin','-y','-f','rawvideo','-s','720x1280','-pix_fmt','rgb24','-r',str(FPS),'-i','-',
     '-i',str(folder/'oil.wav'),'-vf','scale=out_color_matrix=bt709,format=yuv420p','-c:v','libx264',
     '-preset','fast','-crf','17','-threads','5','-g','48','-c:a','aac','-b:a','128k','-color_primaries','bt709',
     '-color_trc','bt709','-colorspace','bt709','-movflags','+faststart',str(file)]
with sp.Popen(cmd,stdin=sp.PIPE) as proc:
    for j,(name,n) in enumerate(shots):
        for i in range(n):
            im=single(name,i) if isinstance(name,str) else paired(name,i)
            if i in [50,n-10]: im.save(folder/f'peek{j}-{i}.jpg',quality=94)
            proc.stdin.write(im.tobytes())
    proc.stdin.close()
    if proc.wait():
        raise RuntimeError("H.264 encode failed")
small=dest/'Mobicat-Oil-13-Mobile.mp4'
sp.run(['ffmpeg','-v','error','-y','-i',str(file),'-vf','scale=432:768:flags=lanczos','-c:v','libx264','-threads','4',
        '-preset','fast','-profile:v','main','-level','3.1','-crf','20','-maxrate','1300k','-bufsize','1900k',
        '-c:a','aac','-b:a','80k','-movflags','+faststart',str(small)],check=True)
