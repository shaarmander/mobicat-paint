"""Edit the paired physical replays for a phone. Diagram layers are captions only."""
import json
import argparse
from functools import lru_cache
from pathlib import Path
import subprocess as sp
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from .takes import W,FPS,PAIRS,ease

H=1152
BG='#11272f'; PAPER='#faf0d5'; WHITE='#fff5de'; GOLD='#ffbd69'
MINT='#8be2cb'; FAINT='#b4c9ca'; RULE='#3d545b'
INTRO=108; DRILL=112; LENGTH=132; SUMMARY=144

@lru_cache(None)
def font(f,n):
    folder=Path('/usr/share/fonts/truetype/artifacts')
    path,sub={
        'r':('dm-sans/DMSans_400Regular.ttf','DejaVuSans'),
        'b':('dm-sans/DMSans_700Bold.ttf','DejaVuSans-Bold'),
        'm':('dm-mono/DMMono_400Regular.ttf','DejaVuSansMono'),
        's':('playfair-display/PlayfairDisplay_400Regular.ttf','DejaVuSerif'),
        'i':('playfair-display/PlayfairDisplay_400Regular_Italic.ttf','DejaVuSerif-Italic')
    }[f]
    return ImageFont.truetype(str(folder/path) if (folder/path).is_file() else sub+'.ttf',n)

def label(im,x,y,s,size=30,color=WHITE,f='r',align='l',width=790):
    pen=ImageDraw.Draw(im)
    while size>12 and pen.textlength(s,font=font(f,size))>width:
        size-=1
    pen.text((x,y),s,fill=color,font=font(f,size),anchor=align+'m')

def page():
    return Image.new('RGB',(W,H),BG)

def tag(im,s):
    label(im,40,45,'MOBICAT  /  PAINT',23,GOLD,'m')
    label(im,W-40,45,s,22,FAINT,'m','r')

def clip(file):
    with sp.Popen(['ffmpeg','-nostdin','-loglevel','error','-threads','2','-i',file,
                   '-pix_fmt','rgb24','-f','rawvideo','-'],stdout=sp.PIPE) as p:
        while data:=p.stdout.read(W*W*3):
            yield Image.frombytes('RGB',(W,W),data)
        if p.wait():raise RuntimeError('Decode failed')

def opening(takes):
    for i,raw in enumerate(clip(takes/'Split.mp4')):
        im=page()
        tag(im,'OIL STUDY    /    04 A+B')
        im.paste(raw.crop((0,49,W,793)),(0,93))
        label(im,40,905,'Learning the brush',67,WHITE,'s')
        label(im,41,1004,'One brush picks up two pigments.',33,FAINT)
        label(im,41,1053,'How close can we get to an intended mark?',33,FAINT)
        yield im
    for _ in range(INTRO-i-1):yield im

def rehearsal(book):
    rows=json.loads((book/'catalog.json').read_text())['swatches']
    plate=page()
    tag(plate,'04 A    /    PRACTICE')
    label(plate,40,129,'Learning to roll',57,WHITE,'s')
    label(plate,41,211,'One filbert at the same pressure and speed.',32,FAINT)
    label(plate,41,255,'Only the roll angle changes.',32,FAINT)
    for y in [300,877]:ImageDraw.Draw(plate).line((40,y,824,y),RULE,2)
    label(plate,42,940,'The controller measures the paint left behind',34)
    label(plate,42,989,'and saves each move for the next canvas.',34)
    label(plate,42,1080,'9 BRUSHES   ·   351 SWATCHES   ·   48 SHORT STROKES',25,MINT,'m')
    chips=[]
    for j,idx in enumerate([176,181,183]):
        s=rows[idx]
        sw=Image.open(book/s['image']).crop((60,156,324,228)).resize((520,142),Image.Resampling.LANCZOS)
        w=s['observations'][0]['widths'][8]
        chips.append((sw,f"{s['move']['roll']}°",f"{w:.2f} mm"))
    for i in range(DRILL):
        im=plate.copy()
        for j,(img,ang,width) in enumerate(chips):
            p=ease((i-14*j)/12)
            if p:
                y=405+183*j
                im.paste(Image.blend(Image.new('RGB',img.size,BG),img,p),(114,y-71))
                label(im,41,y,ang,29,WHITE,'m')
                label(im,W-40,y,width,31,GOLD,'b','r')
        yield im

def paired(takes, tests):
    story=[
       ('A blue ribbon','Hold a steady width of 2.25 mm.',
        'Nylon round','Filbert rolled 60°'),
       ('A lock of fur','Taper from 3.20 through 2.50 to 1.15 mm.',
        'Hog fan','Filbert turning 79°'),
       ('Over a ridge','Pull a 5.20 mm band across set oil.',
        'Nylon filbert','Sable filbert, lighter pressure'),
       ('The missed taper','Aim for 6.10, 4.00 and 0.90 mm along the mark.',
        'Sable filbert','Same brush, turning 46°')]
    for j,name in enumerate(PAIRS):
        title,caption,old,new=story[j]
        pair=[r for r in tests if r['name']==name]
        labelbase=page()
        tag(labelbase,f'04 B    /    TEST   0{j+1} OF 04')
        label(labelbase,39,120,title,53,WHITE,'s')
        label(labelbase,41,192,caption,33,FAINT)
        for k,(text,color,tool) in enumerate([('BEFORE',GOLD,old),('PRACTICED',MINT,new)]):
            y=267+451*k
            label(labelbase,37,y,text,23,color,'m')
            label(labelbase,198,y,tool,27,WHITE,'b',width=383)
        a=clip(takes/(name+'-before.mp4'))
        b=clip(takes/(name+'-after.mp4'))
        for i in range(LENGTH):
            im=labelbase.copy()
            if i<92:captures=next(a),next(b)
            for k,shot in enumerate(captures):
                y=267+k*451
                im.paste(shot.crop((0,245,W,619)),(0,y+35))
                if i>=72:
                    col=(GOLD,MINT)[k]
                    label(im,831,y,f"{pair[k]['mae']:.2f} mm error",27,col,'b','r',226)
            yield im
        if next(a,None) or next(b,None):raise RuntimeError('unexpected take length')

def report(summary,tests):
    im=page()
    tag(im,'04 B    /    RESULTS')
    label(im,40,137,'Width error',61,WHITE,'s')
    label(im,42,221,'16 new marks, measured at three positions each.',32,FAINT)
    before,after=summary['mean_mae_mm']
    for i,(v,c,l) in enumerate([(before,GOLD,'BY BRUSH SIZE'),(after,MINT,'AFTER PRACTICE')]):
        label(im,43+408*i,328,l,24,c,'m')
        label(im,40+408*i,407,f'{v:.2f} mm',63,c,'b')
    pen=ImageDraw.Draw(im)
    pen.line((42,876,822,876),RULE,2)
    for i,v in enumerate([.5,1,1.5]):
        y=876-208*v
        pen.line((42,y,822,y),RULE,1)
        label(im,43,y-23,f'{v:g}',17,FAINT,'m')
    label(im,42,946,f"{summary['wins']} of 16 marks were closer.",43,WHITE,'b')
    label(im,42,1012,'The broad red taper still ended too thick.',32,FAINT)
    label(im,42,1090,'MEAN ABSOLUTE ERROR   /   MILLIMETERS',23,FAINT,'m')
    for i in range(SUMMARY):
        panel=im.copy()
        brush=ImageDraw.Draw(panel)
        for j,row in enumerate(tests):
            x=94+45*(j//2)+17*(j%2)
            value=208*row['mae']*ease((i-j*.5)/16)
            brush.rectangle((x,876-value,x+13,876),[GOLD,MINT][j%2])
        yield panel

def closing(nap):
    contacts=json.loads((nap/'contact.json').read_text())
    presses=len(json.loads((nap/'choices.json').read_text()))
    for i,art in enumerate(clip(nap/'Nap.mp4')):
        im=page()
        tag(im,'04 B    /    ON CANVAS')
        label(im,39,118,'Sunbeam',54,WHITE,'i')
        label(im,823,120,f'{presses} strokes',30,MINT,'b','r')
        im.paste(art,(0,175))
        if i<len(contacts)*.35:caption='The artist chooses each path, color and width.'
        elif i<len(contacts)*.73:caption='Practice guides brush choice, pressure and roll.'
        else:caption='The final marks use measured lift distances.'
        label(im,432,1094,caption,31,WHITE,'r','m')
        yield im
    for _ in range(24):yield im

def audio(folder,nap,count):
    """Original electric piano and quiet procedural contact sounds."""
    from scipy.io.wavfile import write
    from scipy.signal import butter,sosfilt,fftconvolve
    rng=np.random.default_rng(1637)
    sr=48000
    duration=count/FPS
    mix=np.zeros((count*2000,2))
    def add(t,x,pan):
        a=int(t*sr);n=min(len(mix)-a,len(x))
        if n>0:mix[a:a+n]+=x[:n,None]*np.sqrt([.5-pan,.5+pan])
    def note(t,midi,vol,pan):
        sec=np.arange(sr*3)/sr
        phase=sec*2*np.pi*440*2**((midi-69)/12)
        tone=np.sin(phase+.45*np.sin(phase)*np.exp(-4*sec))+.39*np.sin(1.0012*phase)+.11*np.sin(phase*3.006)
        add(t,vol*(1-np.exp(-118*sec))*np.exp(-1.84*sec)*tone,pan)
    chords=[(41,57,60,64,67),(40,55,59,62,67),(38,53,57,60,64),(36,52,55,59,62),
            (34,53,57,60,65),(33,52,55,60,64),(38,53,57,60,64),(31,53,57,59,62)]
    bars=round(duration/2.85)
    beat=duration/(4*bars)
    for k in range(bars):
        p=chords[k%8] if k<bars-2 else [(31,53,57,59,62),(36,52,55,59,64)][k-bars+2]
        for j,n in enumerate(p):note(4*k*beat+j*.034,n,.135 if j==0 else .046,(j-2)*.1)
        if k==bars-1:break
        for j in (1,1.5,2,3,3.5):
            if rng.random()<.28:continue
            n=p[[3,4,3,1,2][int(2*j)-3 if j<3.5 else 4]]
            note((k*4+j)*beat,n+(12 if j>1.5 else 0),.049 if j%1==0 else .028,.22)
    ir=rng.normal(size=sr*2)*np.exp(-3.1*np.arange(sr*2)/sr)
    for ch in [0,1]:mix[:,ch]+=.0026*fftconvolve(mix[:,ch],ir)[:len(mix)]
    env=np.zeros(count)
    for t,length in [(0,97)]+[(INTRO+DRILL+k*LENGTH,74) for k in range(4)]:
        env[t:t+length]=np.sin(np.linspace(0,np.pi,length))**.68
    active=np.array(json.loads((nap/'contact.json').read_text()))
    start=INTRO+DRILL+4*LENGTH+SUMMARY
    env[start:start+len(active)]=np.minimum(1,np.sqrt(active/16))
    noise=sosfilt(butter(2,(850,7300),fs=sr,btype='bandpass',output='sos'),rng.normal(size=len(mix)))
    add(0,noise*.041*np.interp(np.arange(len(mix))/2000,np.arange(count),env),0)
    mix[-2*sr:]*=np.linspace(1,0,2*sr)[:,None]
    write(folder/'score.wav',sr,(mix/np.max(abs(mix))*25999).astype(np.int16))

def movie(folder):
    takes=folder/'film'
    nap=folder/'sunbeam'
    data=json.loads((folder/'validation/results.json').read_text())
    def sequence():
        yield from opening(takes)
        yield from rehearsal(folder/'skills')
        yield from paired(takes,data['tests'])
        yield from report(data['summary'],data['tests'])
        yield from closing(nap)
    with sp.Popen(['ffmpeg','-y','-v','error','-nostdin','-f','rawvideo','-s',f'{W}x{H}',
                   '-r',str(FPS),'-pix_fmt','rgb24','-i','-','-threads','5','-c:v','libx264',
                   '-crf','16','-preset','veryfast','-pix_fmt','yuv420p',folder/'silent.mp4'],
                  stdin=sp.PIPE) as p:
        for n,frame in enumerate(sequence()):
            if n%120==0:print(n,flush=True)
            p.stdin.write(frame.tobytes())
        p.stdin.close()
        if p.wait():raise RuntimeError('Encoding failed')
    audio(folder,nap,n+1)
    opts=['ffmpeg','-v','error','-y','-nostdin','-i',folder/'silent.mp4','-i',folder/'score.wav']
    out=['-ar','44100','-c:a','aac','-b:a','128k','-movflags','+faststart']
    sp.run(opts+['-c:v','copy']+out+[folder/'Brush-Practice.mp4'],check=True)
    sp.run(opts+['-vf','scale=648:864:flags=lanczos','-c:v','libx264','-threads','6',
                  '-profile:v','baseline','-level','3.1','-crf','21','-preset','fast',
                  '-maxrate','2.2M','-bufsize','4M','-g','48']+out+[folder/'Practice-Mobile.mp4'],check=True)

if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('folder',type=Path)
    movie(cli.parse_args().folder)
