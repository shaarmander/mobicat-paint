"""Caption the native 3D takes and draw measurements from their recorded data."""
import sys
import wave
import subprocess as sp
from pathlib import Path
from functools import lru_cache
import numpy as np
from PIL import Image,ImageDraw,ImageFont

W,H=864,1080
bg='#0c1e26'; white='#fdf6e8'; gold='#ffbe76'; mint='#87e5cf'; muted='#b4c9cf';hairline='#31515a'
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from canvas import frames
N=624
@lru_cache(None)
def font(size,mono=False):
    base=Path('/usr/share/fonts/truetype/artifacts')
    family=base/('dm-mono/DMMono_400Regular.ttf' if mono else 'dm-sans/DMSans_700Bold.ttf')
    fallback='DejaVuSansMono.ttf' if mono else 'DejaVuSans-Bold.ttf'
    return ImageFont.truetype(str(family) if family.exists() else fallback,size)
def label(x,y,txt,size,color=white,mono=False,align='lm',limit=810):
    while draw.textlength(txt,font=font(size,mono))>limit and size>12:size-=1
    draw.text((x,y),txt,fill=color,font=font(size,mono),anchor=align)
def stage(part,title,tag):
    global frame,draw
    frame=Image.new('RGB',(W,H),bg)
    draw=ImageDraw.Draw(frame)
    label(32,34,'MOBICAT PAINT   /   '+part,22,gold,True)
    label(832,34,tag,22,mint,True,'rm',389)
    label(30,87,title,44)
def read(scene,w):
    p=sp.Popen(['ffmpeg','-nostdin','-v','error','-threads','1','-i',scene+'.mp4',
                '-pix_fmt','rgb24','-f','rawvideo','-threads','1','-'],stdout=sp.PIPE)
    while buf:=p.stdout.read(3*w*w):
        yield Image.frombytes('RGB',(w,w),buf)
    assert not p.wait()
def sound():
    sr=44100
    rng=np.random.default_rng(448)
    a=np.zeros((round(sr*N/24),2))
    def add(s,y,pan):
        i=round(s*sr);j=min(len(a),i+len(y))
        if j>i:a[i:j]+=y[:j-i,None]*np.sqrt([.5-.5*pan,.5+.5*pan])
    def note(s,m,vol,pan):
        t=np.arange(int(3.2*sr))/sr
        w=t*(2*np.pi*440*2**((m-69)/12))
        y=np.sin(w+.31*np.exp(-2*t)*np.sin(2*w))+.23*np.sin(2.001*w)+.13*np.sin(3*w+.2)
        add(s,y*(1-np.exp(-90*t))*np.exp(-1.8*t)*vol,pan)
    chords=[[38,53,57,60,64],[43,55,59,62,65],[36,52,55,59,62],[41,57,60,64,67],
            [38,53,57,60,64],[43,55,59,62,65],[36,52,55,59,62],[36,55,60,64,67]]
    beat=N/24/48
    for bar,chord in enumerate(chords):
        s=bar*6*beat
        for j,m in enumerate(chord):note(s+.052*j,m,.102 if j==0 else .044,.16*(j-2))
        if bar==7:break
        for j in (1,2,3.5,4,5):
            if (bar+j)%4:note(s+beat*j,chord[1+int(j+bar)%4]+12,.038,.35)
    for lo,hi in [(72,155),(241,274),(300,405)]:
        t=np.linspace(0,1,int((hi-lo)*sr/24))
        noise=rng.normal(size=len(t))
        y=np.convolve(noise,np.ones(6)/6,'same')-np.convolve(noise,np.ones(54)/54,'same')
        add(lo/24,.064*y*np.sin(np.pi*t)**.75,-.25)
    a[-sr:]*=np.linspace(1,0,sr)[:,None]
    with wave.open('audio.wav','wb') as out:
        out.setparams((2,2,sr,len(a),'NONE',''))
        out.writeframes((np.tanh(a*2.1)*31000).astype('<i2').tobytes())
sound()
out=sp.Popen(['ffmpeg','-nostdin','-v','error','-y','-f','rawvideo','-s','864x1080','-pix_fmt','rgb24','-r','24',
              '-i','-','-i','audio.wav','-vf','scale=out_color_matrix=bt709,format=yuv420p','-c:v','libx264',
              '-threads','4','-crf','17','-preset','veryfast','-colorspace','bt709','-color_primaries','bt709',
              '-color_trc','bt709','-c:a','aac','-b:a','144k','-movflags','+faststart','Mobicat-3E1.mp4'],stdin=sp.PIPE)
k=0
def send():
    global k
    draw.rectangle((0,1075,round(W*(k+1)/N),1079),fill=mint)
    out.stdin.write(frame.tobytes())
    k+=1

def chip(y,text,color):
    r=round(draw.textlength(text,font=font(21,True)))+56
    draw.rounded_rectangle((22,y+18,r,y+59),6,fill=bg)
    label(39,y+38,text,21,color,True)

def pair(a,b,offset,top='BEFORE   3E',bottom='AFTER   3E.1'):
    for i,(im,txt,c) in enumerate(((a,top,gold),(b,bottom,mint))):
        y=124+i*411
        frame.paste(im.crop((0,offset,W,offset+405)),(0,y))
        chip(y,txt,c)

def caption(a,b):
    label(29,982,a,32,white)
    label(30,1030,b,24,muted)

def select(name):
    return {int(r['frame']):r for r in np.genfromtxt(name+'.csv',names=True,delimiter=',')}

def render_points(key,record):
    # Same pinhole projection and camera keys as the surface above.
    i,x,y,z,az,angle,span=key
    a,b=np.deg2rad([az,angle])
    ca,sa,cb,sb=np.cos(a),np.sin(a),np.cos(b),np.sin(b)
    matrix=np.array([[ca,-sa,0],[sa*cb,ca*cb,-sb],[sa*sb,ca*sb,cb]])
    def project(p):
        q=(p-[x,y,z])@matrix.T
        q[...,:2]=432+q[...,:2]*(864*1.65)/np.maximum(.1,1.65*span-q[...,2:])
        return q
    panel=Image.new('RGB',(864,864),'#102e39')
    d=ImageDraw.Draw(panel)
    h,points,grid=record
    def line(p,color,width):
        for u,v in zip(p,p[1:]):
            if max(abs(u[1]-432),abs(v[1]-432))<850:
                d.line((u[0],u[1],v[0],v[1]),color,width)
    for gridlines in [grid,grid.transpose(1,0,2)]:
        for l in project(gridlines):
            line(l,'#24515a',1)
    for p in project(h):
        line(p,'#719298',3)
        X,Y=p[-1,:2];d.ellipse((X-5,Y-5,X+5,Y+5),'#8caaad')
    p=project(points[:,:3])
    for idx in p[:,2].argsort():
        X,Y=p[idx,:2]
        r=2.1+2.0*min(1.,points[idx,3]/.00124)**(1/3)
        c=tuple(np.round(np.array([90,219,199])+np.clip((points[idx,2]-.35)/.72,0,1)*np.array([165,-21,-92])).astype(int))
        d.ellipse((X-r,Y-r,X+r,Y+r),fill=c,outline='#183c46',width=1)
    return panel

old=select('oldlift'); new=select('lift'); newpull=select('pull')
oldpull=select('oldpull')
for j,(a,b) in enumerate(zip(read('oldlift-macro',864),read('lift-macro',864))):
    stage('3E.1','Where did the bubbles go?','SAME INSTANT   /   01')
    pair(a,b,314)
    caption('Watch the oil below the bristles.','The old rounded ends inflated as each strand shortened.')
    if j==33:before,after=a.copy(),b.copy()
    send()
for j,(a,b) in enumerate(zip(read('oldlift-separate',864),read('lift-separate',864))):
    stage('3E.1','One lift, two oil models','40× SLOW   /   02')
    pair(a,b,241+int(59*np.clip((j-34)/45,0,1)))
    if j<60:caption('Seven nylon fibers drag through wet paint.','Both runs use the same brush motion, paint load and camera.')
    else:caption('The oil stretches, thins and pulls apart.','The new solver returns oil to the bristles and the film.')
    send()

keys=np.loadtxt('fluid.cam')
records={}
for i,(_,h,z,g,_,p) in enumerate(frames('lift.scene',True,True)):
    if i<211:continue
    if i>259:break
    u,v=np.meshgrid(np.arange(1978,2023),np.arange(1978,2023))
    x,y=u/4,v/4
    a,b=(x/10).astype(int),(y/10).astype(int)
    r,s=x/10-a,y/10-b
    layer=np.where(r+s<=1,(1-r-s)*z[b,a]+r*z[b,a+1]+s*z[b+1,a],
                   (r+s-1)*z[b+1,a+1]+(1-r)*z[b+1,a]+(1-s)*z[b,a+1])
    grid=np.stack([x,y,g[v,u]+layer],-1)
    records[i]=(h[:,:75].reshape(-1,25,3)[:,-7:],p,grid)

for j,a in enumerate(read('lift-fluid',864)):
    key=keys[j];record=records[int(key[0])]
    b=render_points(key,record)
    stage('3E.1','Inside the 3D solver','PARTICLE VIEW   /   03')
    pair(a,b,271,'OIL SURFACE',f'{len(record[1])} PARTICLES')
    caption('Each point carries a share of the oil.','Height runs from teal to gold. Gray lines trace the bristle centers.')
    send()

for j,(a,b) in enumerate(zip(read('oldpull-sweep',864),read('pull-sweep',864))):
    stage('3E.1','A wider brush, a heavier load',('6.7×' if j<108 else '40×')+' SLOW   /   04')
    pair(a,b,int(258+37*min(1,j/100)))
    if j<96:caption('A 42-fiber filbert pushes through thick oil.','Neighboring patches share pressure and exchange momentum.')
    else:caption('Watch the two trails at the front.','In 3E.1 the oil pulls into long ridges before the tips lift free.')
    send()
for j,(a,b) in enumerate(zip(read('oldpull-detail',864),read('pull-detail',864))):
    stage('3E.1','The instant of separation','SAME INSTANT   /   05')
    pair(a,b,287)
    caption('The camera moves around a single frame.',f'The new surface follows {int(newpull[667]["particles"]):,} active oil particles in this shot.')
    send()
for j in range(84):
    stage('3E.1','How much oil did we draw?','VOLUME CHECK   /   06')
    for i,(im,row,col,name) in enumerate(((before,old[222],gold,'3E'),(after,new[222],mint,'3E.1'))):
        y=144+311*i
        frame.paste(im.crop((238,446,610,722)),(28,y))
        t=row['inventory_nL']
        v=row['surface_nL'] if i else row['union_2_5um_nL']
        label(432,y+24,name+'   /   LINER',22,col,True)
        label(427,y+98,f'{v/t:.2f}×',88,col)
        label(432,y+186,'Tracked oil',26,muted)
        label(833,y+186,f'{t:.2f} nL',26,white,True,'rm')
        label(432,y+236,'3D shape',26,muted)
        label(833,y+236,f'{v:.2f} nL',26,white,True,'rm')
    draw.line((28,751,836,751),hairline,2)
    label(30,802,'Local shape volume ÷ tracked oil',32,white)
    label(30,858,'Each model is checked against its own oil inventory.',25,muted)
    label(30,903,'The original shape volume is estimated on a 2.5 µm grid.',25,muted)
    label(30,989,f'{len(new)+len(newpull)} frames checked in 3E.1',27,mint,True)
    label(30,1032,'Experimental oil presets   /   Mobicat Paint',23,muted)
    send()
out.stdin.close()
assert out.wait()==0 and k==N,(k,N)
