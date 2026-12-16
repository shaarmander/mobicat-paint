"""Verify the two H.264 exports and make a visual inspection sheet."""
import json
import subprocess as sp
import sys
from pathlib import Path

import numpy as np
from PIL import Image

dest=Path(sys.argv[1])
for name,w in [('Mobicat-Oil-14-Mobile.mp4',432),('Mobicat-Oil-14.mp4',720)]:
    f=dest/name
    v,a=json.loads(sp.check_output(['ffprobe','-v','error','-show_streams','-of','json',str(f)]))['streams']
    assert (v['width'],v['height'],v['codec_name'],a['codec_name'],v['pix_fmt'])==(w,w*16//9,'h264','aac','yuv420p')
    assert abs(float(v['duration'])-float(a['duration']))<.043
    content=f.read_bytes()
    assert content.index(b'moov')<content.index(b'mdat')
    pix=sp.check_output(['ffmpeg','-v','error','-xerror','-threads','3','-i',str(f),'-filter_threads','2',
                         '-vf','scale=180:320:flags=area','-pix_fmt','rgb24','-f','rawvideo','-','-map','0:a','-f','null','-'])
    frames=np.frombuffer(pix,'u1').reshape(-1,320,180,3)
    assert len(frames)==852 and frames[:,::6,::6].std((1,2,3)).min()>10
    print(name,len(content),len(frames),v['duration'],a['duration'],flush=True)
samples=[55,110,170,285,406,506,535,608,667,700,755,811]
sheet=frames[samples].reshape(2,6,320,180,3).transpose(0,2,1,3,4).reshape(640,1080,3)
Image.fromarray(sheet).save(dest/'check.jpg',quality=96)
