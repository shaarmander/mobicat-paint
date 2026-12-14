"""Caption the native 3D takes and draw measurements from their recorded data."""
import wave
import subprocess as sp
from pathlib import Path
from functools import lru_cache
import numpy as np
from PIL import Image,ImageDraw,ImageFont

W,H=864,1080
bg='#0c1e26'; white='#fdf6e8'; gold='#ffbe76'; mint='#87e5cf'; muted='#b4c9cf';hairline='#31515a'
N=47+120+86+99+172+120+297+120
matrix=np.genfromtxt('convergence.csv',names=True,delimiter=',')
stats=np.array([matrix[k] for k in ('deposited_uL','pickup_uL','normal_mNs','drag_mNs')]).T.reshape(4,3,4)
errors=abs(np.array([stats[-2,-1],stats[-1,-2]])/stats[-1,-1]-1)*100
sample=np.loadtxt('state.csv',delimiter=',',skiprows=1)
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
def footer(left,right=''):
    label(31,1032,left,26,white,False,'lm',534 if right else 804)
    if right:label(834,1032,right,22,mint,True,'rm',254)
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
            [38,53,57,60,64],[45,55,60,64,67],[40,55,59,62,67],[41,53,57,60,64],
            [38,53,57,60,64],[43,55,59,62,65],[36,52,55,59,64],[36,55,60,64,67]]
    beat=N/24/72
    for bar,chord in enumerate(chords):
        s=bar*6*beat
        for j,m in enumerate(chord):note(s+.036*j,m,.102 if j==0 else .044,.16*(j-2))
        if bar==11:break
        for j in (1,2,3.5,4,5):
            if (bar+j)%4:note(s+beat*j,chord[1+int(j+bar)%4]+12,.043,.35)
    for lo,hi in [(47,167),(253,352),(352,524),(644,800),(887,1007)]:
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
              '-color_trc','bt709','-c:a','aac','-b:a','144k','-movflags','+faststart','Mobicat-Oil-3C-3E.mp4'],stdin=sp.PIPE)
k=0
def send():
    global k
    draw.rectangle((0,1075,round(W*(k+1)/N),1079),fill=gold)
    if k in (12,88,219,311,443,608,701,850,960,1040):
        frame.resize((432,540),Image.Resampling.LANCZOS).save('shot%d.jpg'%k,quality=95)
    out.stdin.write(frame.tobytes());k+=1
for view in read('bridge-orbit',864):
    stage('3C–3E','How oil leaves a brush','3D OIL STUDY')
    frame.paste(view,(0,126))
    footer('A frozen instant during liftoff','CAMERA ORBIT')
    send()
for j,views in enumerate(zip(*(read('c%d-grid'%d,432) for d in (4,8,16,32)))):
    stage('3C','One stroke, four resolutions','2,000 HZ  /  18× SLOW')
    for a,im in enumerate(views):
        x=a%2*432;y=a//2*432+126
        frame.paste(im,(x,y))
        draw.rounded_rectangle((x+14,y+14,x+193,y+58),radius=8,fill=bg)
        label(x+103,y+36,['62.50','31.25','15.63','7.81'][a]+' µm',22,white,True,'mm')
    draw.line((432,126,432,990),bg,4);draw.line((0,558,864,558),bg,4)
    footer('Labels show the oil grid spacing','12 FIBERS')
    send()
for j in range(86):
    stage('3C','Do the results converge?','12 SIMULATIONS')
    label(35,172,'Four grid spacings at 1, 2 and 4 kHz',32)
    label(35,231,'CHANGE AT THE TWO FINEST SETTINGS',23,mint,True)
    label(529,316,'Grid',29,white,False,'mm')
    label(737,316,'Time step',29,white,False,'mm')
    for v,title in enumerate(['Paint laid down','Paint picked up','Normal impulse','Drag impulse']):
        y=387+100*v
        draw.line((34,y-44,830,y-44),hairline,2)
        label(35,y,title,30)
        for m,x in enumerate((530,737)):
            label(x,y,f'{errors[m,v]:.2f}%',33,mint if m==0 else gold,True,'mm')
    draw.rounded_rectangle((30,774,834,960),radius=18,fill='#15343d')
    label(55,822,'Largest change',27,muted)
    label(55,895,f'{errors.max():.2f}%',58,mint)
    label(803,822,'Target',27,muted,False,'rm')
    label(803,895,'Below 2%',48,white,False,'rm')
    footer('Relative to the 7.81 µm, 4 kHz run','ONE TEST STROKE')
    send()
for j,im in enumerate(read('oil-focus',864)):
    stage('3D','Bend, roll and reverse','8× SLOW MOTION')
    frame.paste(im,(0,126))
    footer('38 sable fibers, 24 links each','BEND + TWIST')
    send()
data=[np.loadtxt(s+'.data') for s in ['bare','low','oil']]
for j,views in enumerate(zip(*(read(s+'-mixed',768) for s in ('bare','low','oil')))):
    stage('3D','Same motion, different loads','SYNCHRONIZED')
    for a,im in enumerate(views):
        y=126+a*288
        im=im.resize((864,864),Image.Resampling.LANCZOS).crop((0,285,864,570))
        fade=np.clip(1-np.arange(864)/292,0,1)**1.35
        mask=Image.fromarray(np.tile((251*fade).astype('uint8'),(285,1)))
        frame.paste(im,(0,y));frame.paste(bg,(0,y,864,y+285),mask)
        label(21,y+48,['Dry','Light','Loaded'][a],32)
        label(21,y+203,str(int(data[a][j,1])),44,mint)
        label(21,y+249,'IN CONTACT',20,white,True)
    footer('Watch the tips spread and regroup','8× SLOW MOTION')
    send()
for j in range(120):
    stage('3E','Oil softens under shear','MATERIAL TEST')
    idx=min(500,round(j*500/91))
    label(38,184,'Yield stress in pascals',30)
    label(826,186,'SHEARING' if 30<idx<=100 else ('RECOVERING' if idx>100 else 'AT REST'),23,gold,True,'rm')
    left=102;right=816
    def xx(i):return left+(right-left)*i/500
    def yy(value):return 772-value*2.83
    draw.rectangle((xx(30),258,xx(100),773),fill='#483c32')
    for tick in range(0,181,30):
        y=yy(tick)
        draw.line((left,y,right,y),hairline,2)
        label(83,y,str(tick),21,muted,True,'rm')
    for tick in range(6):
        label(xx(100*tick),808,str(tick)+'s',22,muted,True,'mm')
    xy=[(xx(i),yy(v)) for i,v in enumerate(sample[:idx+1,-1])]
    if len(xy)>1:draw.line(xy,mint,width=6)
    x,y=xy[-1];draw.ellipse((x-9,y-9,x+9,y+9),fill=white)
    for i,l in enumerate(['Initial','After shear','After 4 s rest']):
        x=152+278*i;val=sample[[0,100,500][i],-1]
        label(x,895,('%d Pa'%round(val)) if idx>=[0,100,500][i] else '—',36,white,False,'mm')
        label(x,946,l,24,muted,False,'mm')
    footer('Applied shear rate of 600 s⁻¹ for 0.7 s','MODEL RESPONSE')
    send()
pull=read('pull-lifting',864)
for j in range(243):
    stage('3E','Working through impasto' if j<156 else 'Oil stretches during lift','10× SLOW MOTION' if j<156 else '40× SLOW MOTION')
    frame.paste(next(pull),(0,126))
    if j<156:footer('Gold paint picks up the red beneath it','42 FIBERS')
    else:footer('The film pulls into liquid threads','960 SAMPLES / S')
    send()
for j,im in enumerate(read('bridge-rise',864)):
    stage('3E','A closer look at breakup','40× SLOW MOTION')
    frame.paste(im,(0,126))
    footer('Seven nylon fibers lift from wet oil','3D CAPILLARY BRIDGES')
    send()
for im in pull:
    stage('3C–3E','The ridges left behind','MOBICAT PAINT')
    frame.paste(im,(0,126))
    footer('Simulated oil with uncalibrated material presets')
    send()
out.stdin.close()
assert out.wait()==0 and k==N,(k,N)
