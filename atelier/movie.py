"""A phone format edit with native cameras, trial crops and a contact soundtrack."""
import json
import subprocess as sp
from pathlib import Path
import argparse
import numpy as np
from PIL import Image, ImageDraw
from .vision import luma
from practice.movie import W,H,FPS,WHITE,FAINT,MINT,GOLD,RULE,label,clip,page,tag,ease

def art(raw,kind,title,line):
    im=page()
    tag(im,kind)
    label(im,39,109,title,52,WHITE,'s')
    im.paste(raw,(0,166))
    label(im,41,1089,line,32,WHITE)
    return im

def read(folder,kind):
    return [j for j in map(json.loads,(folder/'journal.jsonl').read_text().splitlines())
            if j['kind']==kind]

def zoom(raw,f=1,center=(.5,.5)):
    r=.5/f
    x,y=np.clip(center,r,1-r)
    return raw.resize((W,W),Image.Resampling.BICUBIC,
                      (max(0,(x-r)*raw.width),max(0,(y-r)*raw.height),
                       min(raw.width,(x+r)*raw.width),min(raw.height,(y+r)*raw.height)))

def evidence(folder,cat):
    result=read(folder,'choice')[0]
    assert result['chosen']==5
    path=folder/result['folder']
    plate=page()
    tag(plate,'04 E    /    RECALL' if cat else '04 C    /    PREVIEW')
    label(plate,40,130,'From water to fabric' if cat else 'How much light?',60,WHITE,'s')
    lines=(['The round brush meets a fresh blue fold.','It tries the setting saved at the shoreline.'] if cat else
           ['Five flow settings on the same patch of sea.','The aim is a glint, with blue showing through.'])
    for j,t in enumerate(lines):label(plate,40,213+j*48,t,32,FAINT)
    tests={e['flow']:e for e in result['errors']}
    for j,flow in enumerate([100,5]):
        row=tests[flow]
        y=353+300*j
        color=GOLD if j==0 else MINT
        label(plate,40,y,'FULL FLOW' if j==0 else '5% FLOW   /   SELECTED',27,color,'m')
        if cat:
            value=abs(row['color_step']-result['requested'])
            metric=f'{value:.3f} error'
        else:
            metric=f"+{row['raise_um']:.1f} µm"
        label(plate,824,y,metric,29,color,'m','r')
        crop=Image.open(path/f'flow-{flow}.png')
        crop=crop.resize((784,round(crop.height*784/crop.width)),Image.Resampling.BICUBIC)
        plate.paste(crop,(40,y+49))
    ImageDraw.Draw(plate).line((40,914,824,914),RULE,2)
    if cat:
        label(plate,40,977,'Requested color change     0.320',32,WHITE)
        label(plate,40,1032,f"Measured on the fold          {tests[5]['color_step']:.3f}",32,MINT)
    else:
        label(plate,40,975,'The thinner mark keeps the blue visible.',34,WHITE)
        label(plate,40,1034,'Numbers show added oil height in each crop.',29,FAINT)
    return plate

def eyelid(folder):
    result=read(folder,'edit')[0]
    im=page()
    tag(im,'04 D    /    EXPRESSION')
    label(im,40,132,'Choosing an eyelid',60,WHITE,'s')
    label(im,40,216,'The artist asks for a dark, closed arc.',34,FAINT)
    label(im,40,267,'Four options share the same wet underpainting.',32,FAINT)
    for i,(name,crop) in enumerate(result['crops'].items()):
        x,y=40+i%2*404,344+i//2*296
        best=name==result['choice']
        label(im,x,y+15,['As painted','Thin sable','Umber','Deep violet'][i],30,MINT if best else WHITE,'b')
        pic=Image.open(folder/crop).resize((376,172),Image.Resampling.LANCZOS)
        im.paste(pic,(x,y+55))
        if best:ImageDraw.Draw(im).rectangle((x-3,y+52,x+379,y+230),outline=MINT,width=4)
        label(im,x,y+256,f"Contrast error   {result['loss'][name]:.3f}",23,MINT if best else FAINT,'m')
    label(im,40,998,'Deep violet comes closest at the center.',33,WHITE)
    label(im,40,1056,'The outer corner still looks heavy.',32,GOLD)
    return im

def inspection(folder):
    edit=read(folder,'edit')[-1]
    plate=page()
    tag(plate,'04 D    /    FINAL EDIT')
    label(plate,40,127,'Softening the shoulder',57,WHITE,'s')
    label(plate,40,212,'A sharp edge pulls attention away from the face.',32,FAINT)
    for j,name in enumerate(['keep',edit['choice']]):
        x=40+j*404
        label(plate,x,306,['Before','After the glaze'][j],32,WHITE if not j else MINT,'b')
        crop=Image.open(folder/edit['crops'][name])
        x0,y0=edit['box'][:2]
        def value(x1,y1,x2,y2):
            region=crop.crop(((x1-x0)*4,(y1-y0)*4,(x2-x0)*4,(y2-y0)*4))
            return float(np.median(luma(np.asarray(region))))
        gap=abs(value(202,172,210,175)-value(212,173,220,176))
        pic=crop.resize((376,299),Image.Resampling.LANCZOS)
        plate.paste(pic,(x,347))
        label(plate,x,699,f"Value gap    {gap:.3f}",27,FAINT if j==0 else MINT,'m')
    ImageDraw.Draw(plate).line((40,789,824,789),RULE,2)
    label(plate,40,863,'The brush tries three corrections.',36,WHITE)
    label(plate,40,922,'One stroke softens the join between',36,WHITE)
    label(plate,40,975,'the orange coat and the pale paw.',36,WHITE)
    return plate

def sequence(root,dest):
    hero=Image.open(dest/'Amber-Hour.png')
    for i in range(80):
        raw=zoom(hero,1.86-.64*ease(i/79),(.477,.49))
        yield art(raw,'OIL    /    STUDY 04','Learning to see','Two paintings. One lesson in reflected light.'),0
    for cat in [False,True]:
        folder=root/('amber' if cat else 'tide')
        keys=json.loads((folder/'oil.json').read_text())
        last=0
        for j,raw in enumerate(clip(folder/'oil.mp4')):
            _,n,phase=keys[j]
            if last<n:
                if n==(21 if cat else 17):
                    plate=evidence(folder,cat)
                    for _ in range(128):yield plate,0
                if cat and n==103:
                    plate=eyelid(folder)
                    for _ in range(132):yield plate,0
                if n==(103 if cat else 17):
                    for k,detail in enumerate(clip(folder/'macro.mp4')):
                        yield art(detail,'SLOW MOTION    /    3D','The closed eye' if cat else 'The first reflection',
                              'Dark oil settles along the curve of the lid.' if cat else
                              'The bristles bend and trail a thin film of oil.'),.65 if k<84 else 0
                last=n
            if n==(103 if cat else 17):continue
            if cat:
                crop=.14*(1-ease((n-37)/42))+.052*ease((n-135)/25)*(1-ease((n-175)/30))
                line=('Eight brushes shape a sleeping tabby.' if n<=20 else
                      'Warm light falls across a blue blanket.' if n<55 else
                      'The stripes follow the turn of the head.' if n<103 else
                      'Soft orange strokes frame the closed eye.' if n<140 else
                      'The paw catches a narrow band of light.' if n<178 else
                      'A fine sable draws the whiskers.')
                title='Amber Hour'
            else:
                crop=.05*(1-ease((n-57)/44))
                line=('The first sixteen strokes set the horizon.' if n<17 else
                      'A few broken marks carry light over water.' if n<55 else
                      'The little sail gives the coast its scale.' if n<93 else
                      'The sun is bright enough. Leave it alone.')
                title='Low Tide'
            if crop>0:raw=zoom(raw,1+crop)
            yield art(raw,f"3D OIL    /    {n:03} OF {keys[-1][1]}",title,line),.56 if phase==1 else 0
        assert j+1==len(keys)
        if not cat:
            for _ in range(34):yield art(raw,'FIRST CANVAS    /    112 STROKES',title,line),0
    plate=inspection(root/'amber')
    for _ in range(116):yield plate,0
    for i in range(120):
        raw=zoom(hero,1.23-.23*ease(i/94))
        yield art(raw,'SECOND CANVAS    /    210 STROKES','Amber Hour','Mobicat Paint     /     Oil on simulated linen'),0

def soundtrack(folder,levels):
    from scipy.io.wavfile import write
    from scipy.signal import butter,sosfilt,fftconvolve
    rng=np.random.default_rng(97)
    sr=48000
    mix=np.zeros((len(levels)*2000,2))
    duration=len(levels)/FPS
    def add(t,y,pan):
        a=round(sr*t)
        n=min(len(mix)-a,len(y))
        if n>0:mix[a:a+n]+=y[:n,None]*np.sqrt([.5-pan,.5+pan])
    time=np.arange(4*sr)/sr
    def key(t,n,level,pan):
        x=time*2*np.pi*440*2**((n-69)/12)
        y=np.sin(x+.59*np.sin(2*x)*np.exp(-5*time))+.36*np.sin(x*1.0016)+.17*np.sin(x*2.003)
        add(t,y*level*(1-np.exp(-86*time))*np.exp(-1.35*time),pan)
    chords=[(38,53,57,60,64),(34,53,57,62,65),(41,53,57,60,67),(36,52,55,62,64),
            (34,50,53,57,60),(33,48,53,55,60),(31,50,53,57,62),(36,48,52,55,62)]
    bars=round(duration/3.19)
    beat=duration/(bars*4)
    for i in range(bars):
        notes=chords[i%8] if i<bars-2 else [(36,52,55,58,62),(41,53,57,60,67)][i-bars+2]
        for j,n in enumerate(notes):key(i*4*beat+j*.047,n,.104 if not j else .045,.107*(j-2))
        if i==bars-1:break
        for j,r in enumerate([1,1.5,2.5,3,3.5]):
            if rng.random()<.29:continue
            n=notes[[3,4,3,1,2][j]]+(12 if j>=2 else 0)
            key((i*4+r)*beat,n,.035 if j%2==0 else .024,.17)
    tail=rng.normal(size=sr*2)*np.exp(-3.5*np.arange(sr*2)/sr)
    for k in (0,1):mix[:,k]+=.003*fftconvolve(mix[:,k],tail)[:len(mix)]
    noise=sosfilt(butter(2,(940,6250),fs=sr,btype='bandpass',output='sos'),rng.normal(size=len(mix)))
    add(0,noise*.032*np.interp(np.arange(len(mix))/2000,np.arange(len(levels)),levels),0)
    mix[-2*sr:]*=np.linspace(1,0,2*sr)[:,None]
    write(folder/'sound.wav',sr,(mix/np.max(abs(mix))*25700).astype(np.int16))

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
    sp.run(ins+['-c:v','copy']+opts+[dest/'Practice-to-Paint.mp4'],check=True)
    sp.run(ins+['-vf','scale=648:864:flags=lanczos','-c:v','libx264','-threads','6',
                 '-profile:v','baseline','-level','3.1','-crf','21','-preset','fast',
                 '-maxrate','2.2M','-bufsize','4M','-g','48']+opts+[dest/'Mobicat-Mobile.mp4'],check=True)

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('root',type=Path)
    p.add_argument('dest',type=Path)
    args=p.parse_args()
    movie(args.root,args.dest)
