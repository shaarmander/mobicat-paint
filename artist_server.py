"""Local stdio server. All named artifacts live under the configured folder."""
import io
import os
from pathlib import Path
import threading
from functools import wraps
from mcp.server.fastmcp import FastMCP, Image
from artist import Studio, Action, Name, Medium, Grip

server=FastMCP('Mobicat Paint',instructions=(
    'Call new_canvas or resume, then paint in small batches. Select a tool and dip '
    'before the first mark. Observe often. Use checkpoint for portable editable work.'))
root=Path(os.environ.get('MOBICAT_STUDIO','paintings')).resolve()
lock=threading.RLock()
session=None

def tool(fn):
    @wraps(fn)
    def call(*args,**kwargs):
        with lock:return fn(*args,**kwargs)
    return server.tool()(call)

def live():
    if session is None:raise ValueError('Start or resume a canvas first.')
    return session

def path(name,ext):
    root.mkdir(exist_ok=True,parents=True)
    p=root/(name+ext)
    if p.is_symlink() or p.resolve().parent!=root:raise ValueError('Invalid studio name')
    return p

def replace(s):
    global session
    if session:session.close()
    session=s
    return s.inspect()

@tool
def new_canvas(size:int=900,medium:Medium='oil',grip:Grip='normal',replace_current:bool=False)->dict:
    """Start a square canvas. Checkpoint first to keep current work."""
    if session and not replace_current:raise ValueError('Set replace_current to replace the current session.')
    return replace(Studio(size,medium,grip))

@tool
def inspect_studio()->dict:
    """Get tool specifications, retained wet paint, simulated time, stroke count and artist notes."""
    return live().inspect()

@tool
def paint(actions:list[Action])->dict:
    """Commit 1..64 ordered actions. New tools start empty. Reuse a name with the same specification.
    Colors are RRGGBB. All paths use a 1000-unit board with y down. End at pressure zero to lift.
    Use tool, dip, stroke, rinse, wipe, stir, wait or note. Wipe and stir use amount 0..1.
    Choose steel for knife, cotton for rag and foam for sponge. Only wet tools deposit paint."""
    if not 1<=len(actions)<=64:raise ValueError('Send 1..64 actions.')
    return live().apply(*actions)

@tool
def observe(box:tuple[int,int,int,int]|None=None,limit:int=768)->Image:
    """Return a PNG of the current canvas. Optional [left,top,right,bottom] in board units."""
    if not 64<=limit<=2048:raise ValueError('Use a limit of 64..2048')
    out=io.BytesIO()
    live().observe(box,limit).save(out,'PNG')
    return Image(data=out.getvalue(),format='png')

@tool
def checkpoint(name:Name)->str:
    """Save a new versioned JSON action history, tools and notes. Pick a fresh name each time."""
    target=path(name,'.json')
    live().save(target)
    return str(target)

@tool
def resume(name:Name,replace_current:bool=False)->dict:
    """Rebuild a saved canvas and brush state by replay. May take time for large projects."""
    if session and not replace_current:raise ValueError('Set replace_current to replace the current session.')
    return replace(Studio.load(path(name,'.json')))

@tool
def export_png(name:Name)->str:
    """Save the full-resolution painting without overlays. Requires an unused name."""
    canvas=live().observe()
    p=path(name,'.png')
    with p.open('xb') as out:canvas.save(out,'PNG')
    return str(p)

@tool
def timelapse(name:Name,speed:float=3,side_view:bool=True)->str:
    """Replay from blank to a new MP4 with visible brush and timed lift. Allow time for rendering."""
    p=path(name,'.mp4')
    live().movie(p,speed,side_view)
    return str(p)

@tool
def replay_3d(name:Name,interactive:bool=True,speed:float=4)->str:
    """Save a brush-only replay with a perspective camera. HTML for orbit controls or MP4 for automatic orbit."""
    p=path(name,'.html' if interactive else '.mp4')
    return str(live().spatial(p,speed))

if __name__=='__main__':
    try:server.run(transport='stdio')
    finally:
        if session:session.close()
