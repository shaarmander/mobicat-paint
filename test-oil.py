from pathlib import Path
import runpy
import tempfile
from canvas import capture, frames, ROOT
import numpy as np

audit=runpy.run_path(str(ROOT/'test-canvas.py'))['audit']
with tempfile.TemporaryDirectory() as folder:
    scene=Path(folder)/'bridge.scene'
    capture((ROOT/'Bridge.paint').read_text(),scene,'tight',8)
    audit(scene)
    bridge=False
    last=None
    for pose,hairs,z,g,stats,segments in frames(scene,True,True):
        assert np.isfinite(stats).all() and np.isfinite(segments).all()
        assert stats.size==20 and len(segments)%8==0
        if len(segments) and not pose[2]:
            bridge=True
        if len(hairs):
            links=np.diff(hairs[:,:75].reshape(-1,25,3),axis=1)
            lengths=np.linalg.norm(links,axis=2)
            assert np.allclose(lengths,lengths[:,:1],atol=.00015)
        last=stats
    assert bridge and last[10]>0 and last[9]>=last[10]
    assert last[17]>0 and last[12]>0 and last[14]>0
    assert len(segments)==0
    print('Spatial lift replay, post-release contact and length checks passed')
