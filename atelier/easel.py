"""One continuous physical canvas, with previews isolated by copy-on-write."""
import json
import os
import re
from pathlib import Path
import struct
import subprocess
from dataclasses import dataclass, replace
import numpy as np
from PIL import Image
from practice.brushes import ROOT, ENGINE, PREFIX, SETUP
from practice.plan import PracticeBook, Intent

@dataclass
class Look:
    rgb: np.ndarray
    height: np.ndarray        # µm of oil, including set paint
    mobile: np.ndarray        # µm of wet film
    strokes: int
    frame: int
    ms: int
    packets: int
    deposit: float           # microliters, gross
    pickup: float

    def rect(self,box):
        x,y,r,b=[round(k*4) for k in box]
        if not (0<=x<r<=self.rgb.shape[1] and 0<=y<b<=self.rgb.shape[0]):
            raise ValueError('Box outside painting')
        return np.s_[y:b,x:r]

    def image(self,box=None,limit=None,gray=False):
        a=Image.fromarray(self.rgb[self.rect(box)] if box else self.rgb)
        if gray:a=a.convert('L')
        if limit:a.thumbnail((limit,limit),Image.Resampling.LANCZOS)
        return a

    def stats(self):
        return dict(strokes=self.strokes,frame=self.frame,ms=self.ms,packets=self.packets,
                    deposited_ul=self.deposit,picked_up_ul=self.pickup)

class Easel:
    """Local coordinates start at the top left. Four samples per board unit."""
    def __init__(self,folder,side=200,ground=None,*,engine=ENGINE,setup=SETUP,env=None):
        if not isinstance(side,int) or not 16<=side<=500:raise ValueError('Side must be 16..500')
        if ground is not None and not re.fullmatch(r'[0-9a-fA-F]{6}',ground):
            raise ValueError('Supply a six-digit ground color')
        self.book=PracticeBook(ROOT/'practice/learned.json')
        self.folder=Path(folder)
        self.side=side
        self.offset=o=(1000-side)//2
        under=f'coat {o} {o} {o+side} {o+side} {ground} .52 .72 1 .04\n' if ground else ''
        self.folder.mkdir(parents=True,exist_ok=False)
        self.scene=self.folder/'oil.scene'
        self.log=self.folder/'audit.log'
        self.score=self.folder/'oil.paint'
        self.history=[]
        self.sequence=0
        self._count=0
        reader,sender=os.pipe()
        self.views=os.fdopen(reader,'rb')
        try:
            with self.scene.open('xb') as stream,self.log.open('wb') as log:
                stream.write(struct.pack('<4sII',b'MPC6',1000,0))
                stream.flush()
                self.p=subprocess.Popen([engine,'1000',os.devnull,'spatial','oil'],
                     stdin=subprocess.PIPE,stdout=stream,stderr=log,pass_fds=[sender],
                     env=dict(os.environ if env is None else env,MOBICAT_VIEW_FD=str(sender)))
        finally:os.close(sender)
        self._write(PREFIX+setup+under)

    def _write(self,text):
        with self.score.open('a') as f:f.write(text)
        self.p.stdin.write(text.encode())
        self.p.stdin.flush()

    def _record(self,meta):
        self.history.append(meta)
        with (self.folder/'journal.jsonl').open('a') as f:
            f.write(json.dumps(meta,allow_nan=False)+'\n')

    def mark(self,color,width,*pairs,tool=None,second=None,pressure=None,roll=None,
             turn=None,tilt=None,speed=None,load=None,shape=None,flow=100,
             surface='dry',fill=.99,service='fresh',tempo=None):
        """Return native actions. Widths here are in local drawing units."""
        path=np.asarray(pairs,dtype=float).reshape(-1,2)+self.offset
        widths=np.repeat(width,3) if np.isscalar(width) else np.asarray(width)
        if not np.isfinite(path).all() or len(path)<2:
            raise ValueError('Supply two or more finite XY pairs')
        if tempo is not None and not 0<tempo<=100:raise ValueError('Tempo out of range')
        plan=self.book.plan(Intent(tuple(widths*.25),surface,fill,tool,bool(second)),path)
        tweaks=dict(pressure=pressure,roll=roll,turn=turn,tilt=tilt,speed=speed,
                    dose=load,profile=shape)
        m=replace(plan.move,**{k:v for k,v in tweaks.items() if v is not None})
        if not np.isfinite([m.roll,m.turn,m.tilt,m.speed]).all():
            raise ValueError('Expected finite brush angles and speed')
        if not (0<=flow<=100 and 0<=m.pressure<=1 and 0<=m.dose<=3 and m.speed>0):
            raise ValueError('Invalid brush parameters')
        if service not in ('fresh','keep','reload','wipe'):raise ValueError('Unknown brush service')
        size=np.linalg.norm(np.diff(path,axis=0),axis=1).sum()
        rate=tempo if tempo else max(.8,145/max(65,250*size/m.speed))
        cmd=m.gesture(plan.path,color,second,tempo=rate,service=service!='keep')
        if service=='reload':cmd=cmd.replace('rinse\n','')
        if service=='wipe':cmd=cmd.replace('rinse\n','wipe .8\n')
        return cmd.replace('carry 100 ',f'carry {flow:g} ')

    def apply(self,*moves):
        for text in moves:
            if not text.endswith('\n') or '\f' in text or any(row.split()[:1] in
                    (['look'],['preview']) for row in text.splitlines()):
                raise ValueError('Expected complete score actions')
            self._write(text)
            self._count+=text.count('gesture ')

    def rest(self,ms):
        if not isinstance(ms,int) or not 0<ms<=30000:raise ValueError('Invalid wait')
        self.apply(f'!0.00001\nwait_ms {ms}\n')

    def _read(self,n):
        data=self.views.read(n)
        if len(data)!=n:raise RuntimeError(self.log.read_text()[-1100:] or 'Unexpected end of observation')
        return data

    def look(self,preview=None):
        request=f'look {self.offset} {self.offset} {self.side}\n'
        if preview is None:self._write(request)
        else:
            if '\f' in preview or not preview.endswith('\n') or any(line.split()[:1] in
                    (['look'],['preview']) for line in preview.splitlines()):
                raise ValueError('Invalid preview')
            self.p.stdin.write(('preview\n'+preview+request+'\f').encode())
            self.p.stdin.flush()
        n,count,frame,ms,trial,packets,put,take=struct.unpack('<6i2f',self._read(32))
        if n!=self.side*4 or trial!=int(preview is not None):raise RuntimeError('Wrong snapshot')
        pixels=np.frombuffer(self._read(n*n*7),np.uint8).reshape(n,n,7)
        def depth(i):return (pixels[:,:,i].astype('f')+256.*pixels[:,:,i+1].astype('f'))*.1
        return Look(pixels[:,:,:3].copy(),depth(3),depth(5),count,frame,ms,packets,put,take)

    def checkpoint(self,heading,review='',regions=None):
        from .vision import describe
        look=self.look()
        self.sequence+=1
        prefix=f'view-{self.sequence:02}'
        look.image().save(self.folder/(prefix+'.png'))
        look.image(limit=160,gray=True).save(self.folder/(prefix+'-value.png'))
        points={key:describe(look,box) for key,box in (regions or {}).items()}
        self._record(dict(kind='view',heading=heading,review=review,image=prefix+'.png',
                          regions=points,**look.stats()))
        return look

    def note(self,observation,decision):
        self._record(dict(kind='critique',after=self._count,observation=observation,
                          decision=decision))

    def close(self):
        if self.p.stdin.closed:return
        self.p.stdin.close()
        self.views.close()
        if self.p.wait():raise RuntimeError(self.log.read_text()[-1200:])
        with self.scene.open('r+b') as out:
            out.seek(8)
            out.write(struct.pack('<I',self._count))

    def __enter__(self):return self
    def __exit__(self,*exc):self.close()
