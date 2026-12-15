"""Render the actual brush movies, a force experiment and a section through the shafts."""
from pathlib import Path
import json,sys,subprocess as sp
import numpy as np
from PIL import Image,ImageDraw
from practice.movie import W,H,FPS,page,tag,label,WHITE,MINT,FAINT,GOLD,RULE
from atelier.movie import soundtrack,art
from .comparison import sides,probe,source
from .camera import shots
from .movie import strip

def cylinder_view(q):
    # Orthographic side view of the final 1.45 mm. Seven cylinders, constant
    # diameter, same physical scale on both axes. The applied force is along X.
    w,h=380,487
    canvas=np.zeros((h,w,3),dtype=np.uint8)
    canvas[:]=[20,49,59]
    for i,rod in enumerate(q):
        c=rod[-12:,0]*81+40
        y=420-rod[-12:,2]*81
        mid=np.interp(np.arange(h),y,c)
        x0=int(mid.min()-24)
        x1=int(mid.max()+26)
        du=(np.arange(x0,x1)[None,:]-mid[:,None])/20.25
        dv=(np.maximum(0,np.arange(h)-y[-1])/20.25)[:,None]
        r2=du*du+dv*dv
        z=np.sqrt(np.maximum(0,1-r2))
        light=.43+.45*z-.27*du-.13*dv+.14*np.maximum(0,z*.96-du*.28)**20
        body=np.array((252,167,75) if i==0 else ((105,227,199) if i==6 else (229,210,178)))
        rgb=light[:,:,None]*body[None,None,:]
        part=canvas[:,x0:x1]
        a=np.clip((1-r2)*10+.5,0,1)[:,:,None]
        part[:]=np.clip(rgb*a+(1-a)*part,0,255)
    im=Image.fromarray(canvas)
    pen=ImageDraw.Draw(im)
    # Two short ticks at the foot show the reference and current 7th tip.
    x=40+6*.508*81
    end=q[-1,-1,0]*81+40
    pen.line((x,449,x,474),FAINT,2)
    pen.line((x,462,end,462),MINT,4)
    pen.line((end,450,end,473),MINT,4)
    return im

def experiment():
    runs=[probe(m) for m in [0,1]]
    for frame in range(213):
        k=round(np.interp(frame,[0,12,98,132,205],[0,10,90,90,220]))
        im=page();tag(im,'5.1    /    FORCE TEST')
        label(im,40,123,'Push one hair',55,WHITE,'s')
        label(im,40,212,'Seven dry fibers. I push only the gold one.',31,FAINT)
        label(im,40,269,'Watch the green tip on the far right.',31,MINT)
        for n,(force,q,disp) in enumerate(runs):
            x=40+404*n
            label(im,x,348,['PREVIOUS','COUPLED'][n],25,[GOLD,MINT][n],'m')
            im.paste(cylinder_view(q[k]),(x,382))
            label(im,x+190,931,f'{disp[k,-1]:.1f} µm',45,WHITE,'m','m')
        label(im,432,987,'Seventh tip displacement',27,FAINT,'r','m')
        ImageDraw.Draw(im).line((40,1035,824,1035),RULE,2)
        label(im,40,1084,f'{k:3d} ms',27,FAINT,'m')
        label(im,824,1084,f'Force   {force[k]:.3f} mN',30,GOLD,'m','r')
        yield im,0

def distribution():
    # Same native dry experiment as the previous shot, sampled at 90 ms.
    values=[probe(m)[2][90] for m in (0,1)]
    plate=page();tag(plate,'5.1    /    LOAD SHARING')
    label(plate,40,123,'How far each tip moved',52,WHITE,'s')
    label(plate,41,207,'Only hair 1 received an external force.',32,FAINT)
    label(plate,41,280,'µm AT 90 ms',23,FAINT,'m')
    label(plate,620,280,'PREVIOUS',24,GOLD,'m','r')
    label(plate,817,280,'COUPLED',24,MINT,'m','r')
    pen=ImageDraw.Draw(plate)
    for n in [0,50,100,150]:
        y=796-3*n
        pen.line((120,y,819,y),RULE,2)
        label(plate,99,y,str(n),26,FAINT,'m','r')
    for i in range(7):
        label(plate,154+i*106,836,str(i+1),26,WHITE,'m','m')
    label(plate,468,888,'Hair number',27,FAINT,'r','m')
    pen.line((40,943,824,943),RULE,2)
    before,after=[round(100*float(v[-1]/v[0])) for v in values]
    label(plate,40,1005,f"Hair 7 moved {after}% as far as hair 1.",36,MINT,'b')
    label(plate,40,1074,f'Under the earlier model it moved {before}% as far.',31,WHITE)
    for k in range(116):
        im=plate.copy()
        pen=ImageDraw.Draw(im)
        for dx,color,v in zip((-16,16),(GOLD,MINT),values):
            for j,amount in enumerate(v):
                x=154+j*106+dx
                t=min(1,(k+1)/26)
                y=796-round(3*amount*t*(2-t))
                pen.rectangle((x-12,y,x+12,795),color)
        yield im,0

def coords(p,h):
    z=p[8:11].astype(float)
    across=np.array((z[1],-z[0],0.))
    across/=np.linalg.norm(across)
    u=p[11]*across+p[12]*np.array((across[1],-across[0],0))
    u-=z*np.dot(z,u)
    u/=np.linalg.norm(u)
    v=np.cross(z,u)
    return (h[:,:75].reshape(-1,25,3)-p[5:8])@np.stack((u,v,z),axis=1)

def slice_view(p,h,center,near_tip=False):
    # The true plane cut of each swept, linearly tapered sphere is the union
    # over 0<=t<=1 of |point-start-t*edge|^2 <= (r+t*dr)^2.
    w,ht=784,326
    pitch=120.
    if near_tip:
        # Plane normal to travel, moving horizontally with the handle.
        xy=h[:,:75].reshape(-1,25,3).astype(float)
        v=xy[:,:,[1,2,0]]*np.array([1,-1,1])-center
    else:
        v=coords(p,h)-center
    r=h[:,79:80]+(h[:,80:81]-h[:,79:80])*np.arange(25)/24
    keep=(np.abs(v[:,:,2])<6)&(np.abs(v[:,:,0])<5)&(np.abs(v[:,:,1])<3)
    use=np.flatnonzero(keep.any(axis=1))
    v,r=v[use],r[use]
    hits=np.zeros((ht,w),np.uint8)
    strength=np.zeros_like(hits,dtype=np.float32)
    for chain,radii in zip(v,r):
        lo,hi=chain[:,2]-radii,chain[:,2]+radii
        j=np.where((np.minimum(lo[:-1],lo[1:])<=0)&(np.maximum(hi[:-1],hi[1:])>=0))[0]
        if not len(j):continue
        # Bound the projected surface using every segment that cuts the plane.
        ends=chain[np.r_[j,j+1],:2]*pitch+[w/2,ht/2]
        extra=radii[0]*pitch+2
        a,b=np.maximum(0,np.floor(ends.min(axis=0)-extra)).astype(int)
        c,d=np.minimum((w,ht),np.ceil(ends.max(axis=0)+extra)).astype(int)
        if c<=a or d<=b:continue
        best=np.full((d-b,c-a),-1.,dtype='f')
        for t in j:
            x0,y0,z0=chain[t]
            dx,dy,dz=chain[t+1]-chain[t]
            r0=radii[t]
            dr=radii[t+1]-r0
            X=(np.arange(a,c,dtype='f')[None,:]+.5-w/2)/pitch-x0
            Y=(np.arange(b,d,dtype='f')[:,None]+.5-ht/2)/pitch-y0
            m=np.clip((X*dx+Y*dy-z0*dz+r0*dr)/(dx*dx+dy*dy+dz*dz-dr*dr),0,1)
            metric=1-((X-dx*m)**2+(Y-dy*m)**2+(z0+dz*m)**2)/(r0+dr*m)**2
            np.maximum(best,metric,out=best)
        hits[b:d,a:c]+=best>=0
        np.maximum(strength[b:d,a:c],best,out=strength[b:d,a:c])
    im=np.empty((ht,w,3),np.uint8)
    im[:]=[9,30,36]
    im[hits>0]=[int(x) for x in (210,170,106)]
    inner=strength>.12
    im[inner]=np.array([75,57,44])+np.sqrt(strength[inner])[:,None]*np.array([88,58,28])
    im[hits>1]=[255,71,65]
    return Image.fromarray(im)

def sections(root):
    pairs=zip(*(shots(source(root,'filbert',k)) for k in sides),strict=True)
    # A material plane in the ferrule frame, centered on a baseline crossing.
    earlier=[]
    for i,items in enumerate(pairs):
        if items[0][0][1]!=1:continue
        earlier.append(items)
        if i==23:
            v=coords(*items[0])
            center=v[[232,337],11:13].mean(axis=(0,1))
    plate=page();tag(plate,'5.1    /    CROSS SECTION')
    label(plate,40,117,'Inside the filbert',52,WHITE,'s')
    label(plate,40,199,'The same slice halfway down the brush.',32,FAINT)
    label(plate,40,266,'PREVIOUS',26,GOLD,'m')
    label(plate,40,682,'COUPLED',26,MINT,'m')
    ImageDraw.Draw(plate).ellipse((44,1084,64,1104),fill='#ff4741')
    label(plate,84,1095,'Red shows where two or more hairs overlap.',29,WHITE)
    label(plate,824,266,'1,260 HAIRS',24,FAINT,'m','r')
    for k,pair in enumerate(earlier):
        im=plate.copy()
        for y,(p,h) in zip([300,716],pair):
            im.paste(slice_view(p,h,center),(40,y))
        for _ in range(2+(22 if k==13 else 0)):yield im,0

def parallel(root):
    for before,after in zip(*(strip(root/k,'blue-new') for k in sides),strict=True):
        im=page();tag(im,'5.1    /    WET ROUND')
        label(im,40,111,'One stray hair',50,WHITE,'s')
        for (_,raw,n,a),y,t,col in [(before,208,'PREVIOUS',GOLD),(after,675,'COUPLED',MINT)]:
            label(im,40,y-32,t,26,col,'m')
            label(im,824,y-32,f'{n} touching',26,WHITE,'m','r')
            im.paste(raw.crop((0,243,W,635)),(0,y))
        label(im,40,1110,'Look just below the blue edge as the brush lifts.',30)
        yield im,after[-1]

def jam(root):
    data=json.loads((root/'Contact-audit.json').read_text())['strokes']['flat']
    plate=page();tag(plate,'5.1    /    FLAT BRUSH')
    label(plate,40,116,'Where tips still collide',52,WHITE,'s')
    label(plate,40,194,'Red marks overlap close to the canvas.',32,FAINT)
    for side,k,y in zip(sides,['PREVIOUS','COUPLED'],[259,658]):
        label(plate,40,y,k,26,GOLD if side=='previous' else MINT,'m')
        label(plate,824,y,f"{data[side]['samples_over_10_um']:,} samples over 10 µm",25,WHITE,'m','r')
    total=data['coupled']['links_sampled']/1e6
    label(plate,40,1084,f'Counts cover all {total:.2f} million saved segments per run.',29,FAINT)
    pairs=zip(*(shots(source(root,'flat',k)) for k in sides),strict=True)
    for i,items in enumerate(pairs):
        if i<14:continue
        if i>53:break
        # This cut goes through the deepest intersection in the saved
        # coupled geometry (frame 20, last links of hairs 1394 and 1565).
        center=np.array([494.582,-1.43,items[0][0][5]-33.18])
        im=plate.copy()
        for y,(p,h) in zip([290,689],items):
            im.paste(slice_view(p,h,center,True),(40,y))
        for _ in range(3+(42 if i==20 else 0)):yield im,0

def results(root):
    data=json.loads((root/'Contact-audit.json').read_text())
    plate=page();tag(plate,'5.1    /    VERIFICATION')
    label(plate,40,126,'Peak overlap in microns',54,WHITE,'s')
    label(plate,41,215,'The first two columns compare paint transfer.',31,FAINT)
    label(plate,41,261,'The last shows the new brush after oil moves.',31,FAINT)
    headers=['PREVIOUS','COUPLED','SETTLED']
    colors=[GOLD,MINT,MINT]
    columns=[417,618,820]
    for x,t,c in zip(columns,headers,colors):
        label(plate,x,370,t,26,c,'m','r')
    for j,(key,name) in enumerate(zip(['point','blue','filbert','flat'],['Fine liner','Round','Filbert','Flat'])):
        y=468+j*116
        ImageDraw.Draw(plate).line((41,y-60,824,y-60),RULE,2)
        label(plate,41,y,name,36,WHITE,'b')
        q=data['strokes'][key]
        values=[q['previous']['peak_at_paint_um'],q['coupled']['peak_at_paint_um'],q['coupled']['peak_after_oil_um']]
        for x,v,c in zip(columns,values,colors):
            label(plate,x,y,f'{v:.2f}',37,c,'m','r')
    ImageDraw.Draw(plate).line((41,880,824,880),RULE,2)
    label(plate,40,952,'Some overlap remains under compression.',34,WHITE)
    label(plate,40,1021,'Same hair counts, pressure commands and paths.',30,FAINT)
    label(plate,40,1080,'SOLVER STEP     /     1 MILLISECOND',24,MINT,'m')
    for _ in range(143):yield plate,0

def sequence(root,dest):
    dest.mkdir(parents=True,exist_ok=True)
    for i,raw,n,a in strip(root/'coupled','wide-new'):
        im=page();tag(im,'OIL STUDY    /    5.1')
        im.paste(raw.crop((0,55,W,813)),(0,86))
        label(im,40,918,'How a brush bends',63,WHITE,'s')
        label(im,41,1015,'1,260 hairs share the load',38,WHITE)
        label(im,41,1080,'3D REPLAY     /     TWO-COLOR FILBERT',24,MINT,'m')
        yield im,a
    yield from experiment()
    yield from distribution()
    yield from sections(root)
    yield from parallel(root)
    for i,raw,n,a in strip(root/'coupled','filbert-new'):
        yield art(raw,'5.1    /    CONTACT','A closer look','The shafts slide apart as pressure builds.' if i<80 else 'The tips lift and the bundle springs back.'),a
    yield from jam(root)
    yield from results(root)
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
    sp.run(ins+['-c:v','copy']+opts+[dest/'Shared-Load.mp4'],check=True)
    sp.run(ins+['-vf','scale=648:864:flags=lanczos','-c:v','libx264','-threads','6',
                 '-profile:v','baseline','-level','3.1','-crf','21','-preset','fast',
                 '-maxrate','2.2M','-bufsize','4M','-g','48']+opts+[dest/'Shared-Load-Mobile.mp4'],check=True)

if __name__=='__main__':
    movie(Path(sys.argv[1]),Path(sys.argv[2]))
