"""Render the native brush stream. The paint stays in a separate, clean RGB plane."""
from pathlib import Path
import subprocess as sp
import tempfile
import math
import os
import struct
import numpy as np
from PIL import Image, ImageDraw
from artist import ENGINE, Tool, Stroke, Pause, compile_actions

def packets(studio,speed):
    """Yield (image, tool, header, XYZ/color/load) tuples. Long drying waits are cut."""
    if not .25<=speed<=32:raise ValueError('Use a speed from 0.25 to 32')
    p=studio.project
    tools=[None]
    held=None
    script=[f'!{1/speed}',f'motor {p.grip}']
    rack={}
    for a in p.actions:
        if isinstance(a,Pause):
            script.append(f"rest {float(np.float32(a.ms)*np.float32(.001))}")
            continue
        lines,held=compile_actions([a],rack,held)
        script.extend(lines)
        if isinstance(a,Stroke):tools.append(held)
    if len(tools)==1:raise ValueError('Paint a stroke before recording')
    with tempfile.TemporaryFile() as src:
        src.write(('\n'.join(script)+'\n').encode('ascii'))
        src.seek(0)
        with sp.Popen([ENGINE,str(p.size),os.devnull,'cinema',p.medium],
                      stdin=src,stdout=sp.PIPE,stderr=sp.PIPE) as proc:
            try:
                while raw:=proc.stdout.read(60):
                    data=struct.unpack('=15f',raw)
                    count=int(data[3])
                    fibers=np.frombuffer(proc.stdout.read(count*124),np.float32).reshape(count,31)
                    canvas=Image.frombytes('RGB',(p.size,p.size),proc.stdout.read(3*p.size*p.size))
                    yield canvas,tools[int(data[0])],data,fibers
                if proc.wait():raise RuntimeError(proc.stderr.read().decode())
            finally:
                if proc.poll() is None:proc.terminate()

def overlay(im,tool,data,fibers):
    """Oblique projection of simulated nodes, plus a decorative ferrule and handle."""
    number,phase,active,count,w,x,y,z,ax,ay,az,cr,sr,pressure,total=data
    if not phase:return im
    scale=im.width/1000
    d=ImageDraw.Draw(im,'RGBA')
    skew=np.array([.47,.69])
    root=np.array([x,y])+z*skew
    vec=-np.array([ax,ay])-az*skew
    mag=max(.12,np.linalg.norm(vec))
    if mag<.14:vec=skew*.18
    vec=vec/np.linalg.norm(vec)
    side=np.array([-vec[1],vec[0]])
    if not count:
        # Pads use the measured pose. Their contact proxies have no strand nodes.
        a=math.atan2(-ay,-ax)
        side=np.array([-math.sin(a)*cr+math.cos(a)*sr,math.cos(a)*cr+math.sin(a)*sr])
        vec=np.array([side[1],-side[0]])
        root=np.array([x,y])+z*(np.array([ax,ay])/max(.01,-az))+skew*z
        if tool.head!='knife':
            col='#eed4ac' if tool.head=='rag' else '#d99748'
            d.polygon([tuple(root+w*(.5*math.cos(i*.2)*side+.32*math.sin(i*.2)*vec)) for i in range(32)],col,'#794f38')
            return im
    dia=max(9*scale,w)
    width=dia*.53
    if count:
        xyz=fibers[:,:27].reshape(-1,9,3)
        xy=xyz[:,:,:2]+xyz[:,:,2:]*skew
        width=max(scale*4.5,np.max(np.abs((xy[:,0]-root)@side))+scale*1.7)
        shadow=xyz[:,-1,:2].mean(0)+np.array([-5,6])*scale
        d.line([tuple(shadow),tuple([x,y]),tuple(np.array([x,y])+vec*130*scale)],(13,18,28,28),max(1,int(.77*width)))
        # Back-to-front order. The tips take their color from actual wet film.
        order=np.argsort(xyz.mean(1)[:,2])
        dry={'sable':[174,86,38],'hog':[211,174,117],'goat':[210,192,145],
             'squirrel':[137,131,121]}.get(tool.material,[179,106,55])
        fill=np.clip(fibers[:,30:31]/max(.05,scale),0,1)
        pigment=fibers[:,27:30]
        shade=(.83+.16*np.sin(np.arange(len(xy))*126.4))[:,None,None]
        ratio=np.linspace(0,1,8)[None,:,None]*(.44+.56*fill[:,None,:])
        colors=np.clip((np.array(dry)*(1-ratio)+ratio*pigment[:,None,:])*shade+13,0,255).astype('uint8').tolist()
        coords=xy.round().astype(int).tolist()
        for k in order:
            for j in range(8):
                d.line([tuple(coords[k][j]),tuple(coords[k][j+1])],tuple(colors[k][j]),max(1,round((2.8-.21*j)*scale)))
    height=max(35*scale,min(150*scale,dia*.94))*max(.5,mag)
    neck=max(5*scale,min(15*scale,width*.68))
    def band(a,b,ra,rb,left,right,tint):
        d.polygon([tuple(root+vec*t+side*r*u) for t,r,u in
                   [(a,ra,left),(b,rb,left),(b,rb,right),(a,ra,right)]],tint)
    end=height+360*scale
    for l,r,col in [(-1,1,'#331b1c'),(-.9,.75,'#8a3420'),(-.65,.12,'#ae4b23'),(-.62,-.41,'#ed9450')]:
        band(height,end,neck,neck*.68,l,r,col)
    for l,r,col in [(-1,1,'#3d4c56'),(-.94,.87,'#92a1a0'),(-.84,.19,'#c3cacc'),
                    (-.71,-.53,'#ffefcc'),(.1,.57,'#65757b'),(.67,.74,'#f7e6c8')]:
        band(-scale,height,width,neck*1.08,l,r,col)
    for f in [.04,.13,.83,.93]:
        a=height*f;r=width*(1-f)+neck*1.08*f
        band(a,a+1.6*scale,r,r,-1,1,'#46403c')
        band(a+1.6*scale,a+2.5*scale,r,r,-1,1,'#f3d4a2')
    return im

def export(studio,path,speed=3,side_view=True):
    from panel import panel
    strokes=sum(isinstance(a,Stroke) for a in studio.project.actions)
    n=studio.project.size
    path=Path(path)
    if path.exists():raise FileExistsError(path)
    with tempfile.TemporaryDirectory(dir=path.parent) as tmp:
        target=Path(tmp)/'render.mp4'
        cmd=['ffmpeg','-nostdin','-v','error','-f','rawvideo','-pix_fmt','rgb24','-s',f'{n}x{n+n//4 if side_view else n}',
             '-r','24','-i','-','-vf','pad=ceil(iw/2)*2:ceil(ih/2)*2','-c:v','libx264',
             '-preset','veryfast','-crf','16','-pix_fmt','yuv420p','-movflags','+faststart',str(target)]
        with sp.Popen(cmd,stdin=sp.PIPE) as movie:
            for packet in packets(studio,speed):
                image=overlay(*packet)
                if side_view:image=panel(image,*packet[1:],strokes)
                movie.stdin.write(image.tobytes())
        if movie.returncode:raise RuntimeError('Video encoding failed')
        os.link(target,path)
