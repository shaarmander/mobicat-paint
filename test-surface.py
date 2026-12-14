"""Independent check of recorded spatial poses against the post-transfer film.

Run without arguments for a small overpaint test, or pass an MPC2 capture.
The camera uses 32-bit raster coordinates. Compare at a 1e-4 board-unit
tolerance, including all nodes and 15 interior probes per link.
"""
from pathlib import Path
import struct
import sys
import tempfile

import numpy as np


def sample(grid, x, y):
    x, y = (np.clip(v, 0, len(grid)-1.0000001) for v in (x, y))
    a, b = x.astype(int), y.astype(int)
    u, v = x-a, y-b
    return np.where(u+v <= 1,
                    (1-u-v)*grid[b,a] + u*grid[b,a+1] + v*grid[b+1,a],
                    (u+v-1)*grid[b+1,a+1] + (1-v)*grid[b,a+1] + (1-u)*grid[b+1,a])


def check(path):
    count = failed = contacts = 0
    worst = 0
    t = np.arange(129)/16
    link = np.minimum(t.astype(int), 7)
    with open(path, 'rb') as f:
        magic, n, strokes = struct.unpack('=4sII', f.read(12))
        assert magic == b'MPC2' and 128 <= n <= 2048 and strokes
        grid = np.zeros((n, n), np.float32)
        while head := f.read(60):
            _, phase, active, hairs, *_ = struct.unpack('=15f', head)
            b = np.frombuffer(f.read(int(hairs)*132), np.float32).reshape(-1, 33)
            x, y, w, h = struct.unpack('=4i', f.read(16))
            if w*h:
                grid[y:y+h,x:x+w] = np.frombuffer(f.read(w*h*8),np.float32)[1::2].reshape(h,w)
            if phase not in (1,2) or not hairs:
                continue
            contacts += active > 0
            nodes = b[:,:27].astype(float).reshape(-1,9,3)
            radius = b[:,31:32]+(b[:,32:33]-b[:,31:32])*t/8
            assert np.all(radius > 0)
            probes = nodes[:,link]+np.diff(nodes,axis=1)[:,link]*(t-link)[None,:,None]
            x, y, z = probes.transpose(2,0,1)
            penetration = sample(grid,x,y)+radius-z*(1000/n)
            assert np.isfinite(penetration).all()
            count += penetration.size
            failed += np.count_nonzero(penetration > .0001)
            worst = max(worst,penetration.max())
    print(f'{contacts} loaded frames, {failed}/{count} probes over tolerance, peak {worst:.8g}')
    assert contacts and not failed


if __name__ == '__main__':
    if sys.argv[1:]:
        check(sys.argv[1])
    else:
        from artist import Studio
        from spatial import capture
        with tempfile.TemporaryDirectory() as folder, Studio(360) as s:
            s.tool('base', 65, 'flat', 'hog')
            s.dip('1c4763', 2)
            s.stroke([(440,300,0),(440,500,1),(440,710,0)])
            s.tool('fine', 5, 'rigger', 'sable')
            s.dip('ffeda1', 1)
            s.stroke([(350,500,0),(440,500,.85),(570,515,0)])
            path = Path(folder)/'test.scene'
            capture(s.project,path,1)
            check(path)
