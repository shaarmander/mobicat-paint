"""Disk-backed tiled substrate. World keys are quarter mm, tile indices are pixels."""
import ctypes as ct
from dataclasses import replace
import sqlite3
import struct
import zlib

import numpy as np
from .oil import Board, P, check, lib, spline, encode

lib.origin14.argtypes = [P,ct.c_float,P,ct.c_int,ct.c_int,ct.c_int]


class Sheet:
    """One reusable device window. Cold tiles retain all 44 channels losslessly."""
    def __init__(self, file, mm=250, um=25, window=640, tile=64):
        self.side = round(mm*1000/um)
        self.pitch = um/250
        self.tile = tile
        self.window = window
        if not (15<=um<=30 and 32<=window<=min(self.side,4096) and self.side<=32000 and tile>=8 and window%tile==0):
            raise ValueError("Invalid sheet dimensions")
        self.db=sqlite3.connect(file)
        self.db.executescript("""
        PRAGMA cache_size=-8192;
        CREATE TABLE IF NOT EXISTS tile(x INT,y INT,data BLOB,volume REAL,PRIMARY KEY(x,y));
        CREATE TABLE IF NOT EXISTS state(id INTEGER PRIMARY KEY,side INT,um REAL,tile INT,clock REAL);
        CREATE TABLE IF NOT EXISTS tool(name TEXT PRIMARY KEY,fibres BLOB);
        """)
        self.db.execute("INSERT OR IGNORE INTO state VALUES(1,?,?,?,0)",(self.side,um,tile))
        self.db.commit()
        row=self.db.execute('SELECT side,um,tile,clock FROM state').fetchone()
        if row[:3]!=(self.side,um,tile):
            self.db.close()
            raise ValueError("Existing sheet has different geometry")
        self.clock=row[3]
        self.board=Board(window,window*self.pitch,solver='studio')
        for name,blob in self.db.execute("SELECT name,fibres FROM tool"):
            self.board.brushes[name]=np.frombuffer(blob,'f').reshape(-1,60).copy()

    def __enter__(self):
        return self

    def __exit__(self,*_):
        self.close()

    def close(self):
        self.board.close()
        self.db.close()

    def volume(self):
        return self.db.execute('SELECT coalesce(sum(volume),0) FROM tile').fetchone()[0]

    def read(self,x,y):
        """Read an aligned tile. The last tile may extend past the active canvas."""
        r=self.db.execute("SELECT data FROM tile WHERE x=? AND y=?",(x,y)).fetchone()
        return None if r is None else np.frombuffer(zlib.decompress(r[0]),'f').reshape(self.tile,self.tile,44)

    def pages(self,x,y):
        T=self.tile
        for ty in range(y//T*T,y+self.window,T):
            for tx in range(x//T*T,x+self.window,T):
                l,t=max(x,tx),max(y,ty)
                w,h=min(x+self.window,tx+T)-l,min(y+self.window,ty+T)-t
                yield tx,ty,(l-x,t-y,w,h),np.s_[t-ty:t-ty+h,l-tx:l-tx+w]

    def mount(self,x,y,*,shade=True):
        b=self.board
        check(lib.origin14(b.ptr,b.pitch,b.ground.ctypes.data,x,y,self.side))
        b.clock=self.clock
        b.depth.fill(0)
        b._wet.clear()
        for tx,ty,box,crop in self.pages(x,y):
            a=self.read(tx,ty)
            if a is not None:
                region=a[crop].copy()
                l,t,w,h=box
                region[region[:,:,30]==0,32]=1
                region[:,:,30]=b.ground[t:t+h,l:l+w]
                b.saved(box,region)
                b.depth[t:t+h,l:l+w]=region[:,:,0:30:10].sum(2)

        if shade:
            rgba=np.empty((self.window,self.window,4),'f')
            check(lib.settle(b.ptr,0,0,self.window,self.window,b.pitch,self.clock,0,b.opacity,rgba.ctypes.data))
            b.rgb[:]=encode(rgba[:,:,:3])

    def export_png(self,file,box=None):
        """Render the saved sheet or a crop, using a one-pixel halo for normals."""
        x0,y0,width,height=(0,0,self.side,self.side) if box is None else box
        if min(x0,y0)<0 or min(width,height)<1 or x0+width>self.side or y0+height>self.side:
            raise ValueError("Image outside sheet")
        stride=self.window-2
        def start(coord):
            return max(0,min(coord-1,self.side-self.window))
        with open(file,'wb') as out:
            def chunk(name,data):
                out.write(struct.pack('>I',len(data))+name+data+struct.pack('>I',zlib.crc32(name+data)))
            out.write(bytes.fromhex('89504e470d0a1a0a'))
            chunk(b'IHDR',struct.pack('>IIBBBBB',width,height,8,2,0,0,0))
            stream=zlib.compressobj(3)
            for top in range(y0,y0+height,stride):
                h=min(stride,y0+height-top)
                row=np.empty((h,width,3),'u1')
                for left in range(x0,x0+width,stride):
                    w=min(stride,x0+width-left)
                    x,y=start(left),start(top)
                    self.mount(x,y)
                    im=self.board.image()
                    row[:,left-x0:left-x0+w]=np.asarray(im)[top-y:top-y+h,left-x:left-x+w]
                for scan in row:
                    data=stream.compress(bytes(1)+scan.tobytes())
                    if data:chunk(b'IDAT',data)
            chunk(b'IDAT',stream.flush())
            chunk(b'IEND',b'')

    def flush(self,x,y):
        for tx,ty,box,crop in self.pages(x,y):
            a=self.board.saved(box)
            stored=self.read(tx,ty)
            if stored is None and not a[:,:,0:30:10].any():
                continue
            data=stored.copy() if stored is not None else np.zeros((self.tile,self.tile,44),'f')
            data[crop]=a
            volume=float(data[:,:,0:30:10].sum(dtype=float)*.001*(self.pitch*.25)**2)
            self.db.execute('INSERT OR REPLACE INTO tile VALUES(?,?,?,?)',
                            (tx,ty,zlib.compress(data.tobytes(),1),volume))

    def mark(self,m,trial=False):
        b=self.board
        roots,shape=b.rack(m)
        if not len(roots):
            raise ValueError('Unsupported tool')
        margin=np.hypot(m.width*.5+1.6,np.abs(roots[:,1]).max()*4+shape[2]*.52)
        room=self.window-2*(int(np.ceil(margin/self.pitch))+16)
        if room<=0:
            raise ValueError('Increase window for this tool')
        path,length=spline(m.path)
        path=path.astype(float)
        if np.any(path[:,:2]<0) or np.any(path[:,:2]>self.side*self.pitch):
            raise ValueError("Path outside sheet")
        pieces=max(1,int(np.ceil(length/(room*self.pitch))))
        old=b.brushes.copy()
        sets=b.sets.copy()
        book=(b.number,b.gross,b.pickup)
        clock=self.clock
        totals={'windows':pieces,'steps':0,'bricks':0,'deposited_ul':0.,'picked_ul':0.,'seconds':0.}
        self.db.execute("BEGIN IMMEDIATE")
        try:
            for i in range(pieces):
                lo,hi=i/pieces,(i+1)/pieces
                ts=np.r_[lo,path[(path[:,3]>lo)&(path[:,3]<hi),3],hi]
                pts=np.column_stack([np.interp(ts,path[:,3],path[:,k]) for k in range(3)])
                mid=.5*(pts[:,:2].max(0)+pts[:,:2].min(0))
                origin=np.rint(mid/self.pitch-self.window/2).astype(int)
                origin=np.clip(origin,0,self.side-self.window)
                origin-=origin%2
                x,y=map(int,origin)
                self.mount(x,y,shade=False)
                b.continuation=i>0
                b.more=i+1<pieces
                pts[:,:2]-=origin*self.pitch
                v=b.mark(replace(m,path=pts.tolist(),reload=m.reload if i==0 else False))
                self.flush(x,y)
                totals['deposited_ul']+=v.ink
                totals['picked_ul']+=v.pickup
                totals['steps']+=v.steps
                totals['seconds']+=v.seconds
                totals['bricks']=totals['bricks']+v.active_bricks if v.active_bricks>=0 else -1
            self.db.execute("INSERT OR REPLACE INTO tool VALUES(?,?)",(m.tool,b.brushes[m.tool].tobytes()))
            self.clock+=totals['seconds']+.24
            self.db.execute("UPDATE state SET clock=?",(self.clock,))
            if trial:
                self.db.rollback()
                self.clock=clock
                b.brushes=old
            else:
                self.db.commit()
        except BaseException:
            self.db.rollback()
            self.clock=clock
            b.brushes=old
            raise
        finally:
            if trial or self.clock==clock:
                b.sets=sets
                b.number,b.gross,b.pickup=book
                b.clock=clock
            b.continuation=b.more=False
        return totals
