"""Portable, validated painting actions and a live connection to Mobicat Paint."""
from __future__ import annotations
from typing import Annotated, Literal, Union
from pathlib import Path
import math
import subprocess
import os
from PIL import Image
from pydantic import BaseModel, ConfigDict, Field

ENGINE = Path(__file__).resolve().with_name("mobicat-paint")
Name = Annotated[str, Field(pattern=r"^[a-zA-Z][a-zA-Z0-9_-]{0,30}$")]
Coord = Annotated[float, Field(ge=-500, le=1500)]
Unit = Annotated[float, Field(ge=0, le=1)]
Color = Annotated[str, Field(pattern="^[a-fA-F0-9]{6}$")]
Point = tuple[Coord, Coord, Unit]
Medium = Literal['oil','acrylic','gouache','watercolor']
Grip = Literal['normal','firm','loose','off']

class Model(BaseModel):
    model_config = ConfigDict(extra='forbid', allow_inf_nan=False, frozen=True)

class Tool(Model):
    op: Literal['tool'] = 'tool'
    name: Name
    width: float = Field(ge=1,le=300)
    head: Literal['flat','round','bright','filbert','mop','fan','rigger','dagger',
                  'comb','deerfoot','rag','sponge','knife']
    material: Literal['nylon','mixed','hog','sable','squirrel','goat','cotton','foam','steel']
    wear: Unit = 0

class Dip(Model):
    op: Literal['dip'] = 'dip'
    color: Color
    dose: float = Field(default=1,gt=0,le=3)
    second: Color | None = None
    fraction: Unit = .5

class Service(Model):
    op: Literal['wipe','rinse','stir']
    amount: Unit = 1

class Stroke(Model):
    op: Literal['stroke'] = 'stroke'
    points: tuple[Point,...] = Field(min_length=2,max_length=80,
        description="Ordered [x,y,pressure] triples. Board 0..1000 from top left. Pressure 0 lifts, 1 presses.")
    ms: int = Field(default=500,ge=100,le=6000)
    technique: Literal['pull','scumble','feather','glaze','dab'] = 'pull'
    tilt: float = Field(default=24,ge=1,le=60)
    roll: float = Field(default=0,ge=-180,le=180)
    turn: float = Field(default=0,ge=-150,le=150)
    yaw: float | None = Field(default=None,ge=-360,le=360,description="Degrees clockwise. Omit to follow tangent.")
    strength: int = Field(default=100,ge=1,le=100)

class Pause(Model):
    op: Literal['wait'] = 'wait'
    ms: int = Field(ge=1,le=30000)

class Note(Model):
    op: Literal['note'] = 'note'
    text: str = Field(min_length=1,max_length=2000)

Action = Annotated[Union[Tool,Dip,Service,Stroke,Pause,Note],Field(discriminator='op')]

class Project(Model):
    version: Literal[1] = 1
    size: int = Field(ge=128,le=2048,default=900)
    medium: Medium = 'oil'
    grip: Grip = 'normal'
    actions: tuple[Action,...] = Field(default=(),max_length=12000)

def blend(a,b,f):
    def ks(i):
        r=(i+35)/290
        return (1-r)**2/(2*r)
    out=[]
    for x,y in zip(bytes.fromhex(a),bytes.fromhex(b)):
        k=ks(x)*(1-f)+ks(y)*f
        out.append(round(290/(1+k+math.sqrt(k*k+2*k))-35))
    return bytes(out).hex()

def gesture(s,tool):
    # Pickup, compliance, lateral displacement and relative transfer.
    pickup,flex,spread,weight={
        'pull':(.24,.86,.13,1),'feather':(1.35,1.2,.22,.7),
        'scumble':(.6,1.18,.2,.55),'glaze':(.08,.84,.055,.36),
        'dab':(.26,.65,.1,1)}[s.technique]
    yield f'brush 1 {pickup} {flex} 0 0 {spread} 1'
    yield f'gesture {s.technique} carry {s.strength*weight} {tool.width} {s.ms}'
    pts=s.points
    lengths=[0.]
    for a,b in zip(pts,pts[1:]):
        lengths.append(lengths[-1]+math.dist(a[:2],b[:2]))
    yaw=0
    for i,(x,y,p) in enumerate(pts):
        t=(i*1.1+(s.ms-1.1*(len(pts)-1))*(lengths[i]/lengths[-1] if lengths[-1] else i/(len(pts)-1)))/s.ms
        a,b=pts[max(i-1,0)],pts[min(i+1,len(pts)-1)]
        angle=math.degrees(math.atan2(b[1]-a[1],b[0]-a[0]))
        yaw=s.yaw if s.yaw is not None else math.remainder(yaw+math.remainder(angle-yaw,360),720)
        yield f'at {100*t:.6f} {x} {y} {p} {yaw:.5f} {s.tilt} {s.roll+t*s.turn:.4f}'
    yield 'end'

def compile_actions(actions,tools,held):
    lines=[]
    for action in actions:
        if isinstance(action,Note):continue
        if isinstance(action,Pause):
            lines.append(f'wait_ms {action.ms}')
        elif isinstance(action,Tool):
            a=action
            fixed={'knife':'steel','sponge':'foam','rag':'cotton'}
            if (a.head in fixed and fixed[a.head]!=a.material) or (a.head not in fixed and a.material in fixed.values()):
                raise ValueError('Use steel knife, foam sponge, cotton rag or a hair material.')
            if a.name=='off' or tools.setdefault(a.name,a)!=a or len(tools)>32:
                raise ValueError('Use up to 32 unique names with fixed specifications. off is reserved.')
            held=a
            lines.append(f'tool {a.name} {a.width} {a.head} {a.material} {a.wear}')
        elif held is None:raise ValueError('Select a tool first')
        elif isinstance(action,Dip):
            color=blend(action.color,action.second,action.fraction) if action.second else action.color
            lines.append(f'dip {color} {action.dose}')
        elif isinstance(action,Service):
            lines.append('rinse' if action.op=='rinse' else f'{action.op} {action.amount}')
        else:lines.extend(gesture(action,held))
    return lines,held

class Studio:
    """A single artist session. The engine stays alive across batches."""
    def __init__(self,size=900,medium='oil',grip='normal'):
        self.project=Project(size=size,medium=medium,grip=grip)
        self.tools={}
        self.held=None
        self.log=[f'paint {medium}',f'motor {grip}']
        self.proc=None
        self._start()

    def _start(self):
        self.proc=subprocess.Popen([ENGINE,str(self.project.size),os.devnull,'pipe'],
            stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
        self._send(self.log)

    def _send(self,lines):
        self.proc.stdin.write(('\n'.join(lines)+'\n').encode('ascii'))
        self.proc.stdin.flush()

    def _state(self):
        self._send(['status'])
        line=self.proc.stdout.readline()
        if not line:raise BrokenPipeError('engine stopped')
        clock,n,length=line.split()
        inventory={}
        for _ in range(int(length)):
            key,wet,count=self.proc.stdout.readline().split()
            inventory[key.decode()]=dict(wet=float(wet),elements=int(count))
        return dict(time=float(clock),strokes=int(n),inventory=inventory)

    def apply(self,*actions):
        actions=Project(actions=actions).actions
        if len(self.project.actions)+len(actions)>12000:raise ValueError('Project full')
        tools=self.tools.copy()
        lines,held=compile_actions(actions,tools,self.held)
        try:
            self._send(lines)
            state=self._state()
        except BrokenPipeError:
            error=self.proc.stderr.read().decode()
            self.close()
            self._start()
            raise ValueError(error or 'Engine rejected batch') from None
        self.log.extend(lines)
        self.tools,self.held=tools,held
        self.project=self.project.model_copy(update={'actions':self.project.actions+actions})
        return state

    def tool(self,name,width,head,material,wear=0):
        return self.apply(Tool(name=name,width=width,head=head,material=material,wear=wear))

    def dip(self,color,dose=1,**kw):
        return self.apply(Dip(color=color,dose=dose,**kw))

    def stroke(self,points,**kw):
        return self.apply(Stroke(points=points,**kw))

    def inspect(self):
        return dict(**self._state(),held=self.held.name if self.held else None,
            tools={n:t.model_dump() for n,t in self.tools.items()},medium=self.project.medium,
            size=self.project.size,grip=self.project.grip,
            notes=[a.text for a in self.project.actions if isinstance(a,Note)])

    def observe(self,box=None,limit=2048):
        n=self.project.size
        self._send(['snapshot'])
        im=Image.frombytes('RGB',(n,n),self.proc.stdout.read(n*n*3))
        if box is not None:
            l,t,r,b=box
            if not (0<=l<r<=1000 and 0<=t<b<=1000):raise ValueError('Invalid view')
            im=im.crop((int(l*n/1000),int(t*n/1000),math.ceil(r*n/1000),math.ceil(b*n/1000)))
        im.thumbnail((limit,limit),Image.Resampling.LANCZOS)
        return im

    def save(self,path):
        with Path(path).open('x',encoding='utf8') as out:
            out.write(self.project.model_dump_json()+'\n')

    @classmethod
    def load(cls,path):
        p=Project.model_validate_json(Path(path).read_bytes())
        s=cls(p.size,p.medium,p.grip)
        try:s.apply(*p.actions)
        except Exception:
            s.close()
            raise
        return s

    def movie(self,path,speed=3,side_view=True):
        from camera import export
        export(self,path,speed,side_view)

    def spatial(self,path,speed=4,width=1080,**options):
        """Export an orbit movie (.mp4) or an offline 3D viewer (.html)."""
        from spatial import export
        return export(self.project,path,speed,width,**options)

    def close(self):
        if self.proc:
            self.proc.terminate()
            self.proc.wait()
            for stream in (self.proc.stdin,self.proc.stdout,self.proc.stderr):stream.close()
            self.proc=None

    def __enter__(self):return self
    def __exit__(self,*args):self.close()
