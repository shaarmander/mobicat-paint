"""Conservative patch refinement for selected marks in full paintings."""
from dataclasses import replace
import numpy as np
from .oil import Board, Trace, encode, spline


def refine(board,m,scale=5):
    """Lift coarse cells, evolve one stroke, then restrict by pigment mass."""
    p,_=spline(m.path)
    centre=(p[:,:2].max(0)+p[:,:2].min(0))*.5
    size=int(np.ceil((np.ptp(p[:,:2],axis=0).max()+m.width+64)/board.pitch))
    left,top=map(int,np.clip(np.rint(centre/board.pitch-size/2),0,board.side-size))
    n=size*scale
    box=(left,top,size,size)
    src=board.saved(box)
    local=replace(m,path=[(x-left*board.pitch,y-top*board.pitch,w) for x,y,w in m.path])
    with Board(n,size*board.pitch,solver='studio') as b:
        b.clock=board.clock
        field=src.repeat(scale,0).repeat(scale,1)
        field[:,:,30]=b.ground
        b.saved((0,0,n,n),field)
        b.depth[:]=field[:,:,0:30:10].sum(2)
        del field
        v=b.mark(local)
        field=b.saved((0,0,n,n))
        for i in (0,10,20):
            field[:,:,i+1:i+10]*=field[:,:,i:i+1]
        avg=field.reshape(size,scale,size,scale,44).mean((1,3),dtype=float).astype('f')
        del field
        for i in (0,10,20):
            avg[:,:,i+1:i+10]/=np.maximum(avg[:,:,i:i+1],1.e-10)
        avg[:,:,30]=src[:,:,30]
        board.saved(box,avg)
        raw=np.zeros((size,size,17),'f')
        # Recompute coarse reflectance from the three restricted reservoirs
        # through the native optics pass with zero elapsed time.
        from .oil import check,lib
        rgba=np.empty((size,size,4),'f')
        check(lib.settle(board.ptr,*box,board.pitch,board.clock,0,board.opacity,rgba.ctypes.data))
        raw[:,:,:4]=rgba
        q=np.zeros((n,n,13),'f')
        q[:,:,0]=1
        q[v.region()]=v.raw[:,:,4:]
        raw[:,:,4:]=q.reshape(size,scale,size,scale,13).mean((1,3))
        trace=Trace(box,raw,p,v.guides,v.ink,v.pickup,v.seconds,steps=v.steps,active_bricks=v.active_bricks)
        board.rgb[trace.region()]=encode(rgba[:,:,:3])
        board.depth[trace.region()]=rgba[:,:,3]
        board.number+=1
        board.gross+=v.ink
        board.pickup+=v.pickup
        board._wet.append((box,board.clock))
        board.clock+=v.seconds+.24
        board.sets.update(b.sets)
        return trace
