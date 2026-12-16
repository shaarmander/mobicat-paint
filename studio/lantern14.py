"""Re-solve one exact gesture on the saved in-progress After Rain underpainting."""
import sys,json
from pathlib import Path
from dataclasses import replace
import numpy as np
from scipy.ndimage import map_coordinates
from .demo14 import view,capture
from .oil import Board,Mark


def study(folder):
    m=json.loads((folder/'gesture.json').read_text())
    clock=m.pop('clock')
    m=Mark(**m)
    origin=np.array([100.,218.])
    m=replace(m,path=[(float(x-origin[0]),float(y-origin[1]),w) for x,y,w in m.path])
    n=800
    coords=np.arange(n)+.5
    x=((coords*.1+origin[0])*1.8-144).astype(int)
    y=((coords*.1+origin[1])*1.8-378).astype(int)
    def load(name):
        data=np.load(folder/(name+'.npy'))
        # Reconstruct the coarse film without imposing square step edges.
        # Filter pigment mass and volume together at each depth.
        xx=(coords*.1+origin[0])*1.8-144-.5
        yy=(coords*.1+origin[1])*1.8-378-.5
        field=np.empty((n,n,44),"f")
        grid=np.array(np.meshgrid(yy,xx,indexing='ij'))
        for j in range(44):
            src=data[:,:,j]
            if j<30 and j%10:
                src=src*data[:,:,j-j%10]
            field[:,:,j]=map_coordinates(src,grid,order=1,mode='nearest')
            if j<30 and j%10:
                field[:,:,j]/=np.maximum(1.e-9,field[:,:,j-j%10])
        return field
    with Board(n,solver='studio') as b:
        b.clock=clock
        box=(0,0,n,n)
        old=load('after')
        before=load('before')
        old[:,:,30]=before[:,:,30]=b.ground
        b.saved(box,before)
        b.depth[:]=before[:,:,0:30:10].sum(axis=2)
        camera=dict(mm=9.25,angle=63,centre=(10000,10000),direction=1)
        view(b,old,None,m,**camera).save(folder/'coarse.png')
        capture(folder,'lantern',b,m,**camera,count=89)
        new=b.saved(box)
        final=view(b,new,None,m,**camera)
        final.save(folder/'fine.png')
        for label,data in [('old',old),('new',new)]:
            depth=data[:,:,0:30:10].sum(2)
            np.save(folder/(label+'-depth.npy'),depth)
        # Both panels have the same projection, illumination and physical width.
        # Native resolution comparison. The coarser source has no hidden detail.
        for image,stem in [(old,'old'),(new,'new')]:
            view(b,image,None,m,mm=14.2,angle=68,centre=(10000,10000),size=(970,715)).save(folder/(stem+'-close.png'))

if __name__=='__main__': study(Path(sys.argv[1]))
