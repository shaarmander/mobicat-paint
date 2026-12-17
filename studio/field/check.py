"""Verify every decoded alpha frame against the matching studio schedule."""
import json, subprocess as sp,sys
from pathlib import Path
import numpy as np

def check(folder):
    path=folder/'Easel.webm'
    meta=json.loads(sp.check_output(['ffprobe','-v','error','-of','json','-show_streams',path]))
    stream,=meta['streams']
    assert (stream['codec_name'],stream['width'],stream['height'],stream['r_frame_rate'])==('vp9',1080,1920,'24/1')
    frames=int(Path('duration.txt').read_text())
    assert 0<frames<=2160
    shots=np.loadtxt('exposures.txt',dtype=int,skiprows=1)
    macros=np.repeat((shots[:,0]==2)&(shots[:,1]>0),shots[:,2])
    assert len(macros)==frames
    data=sp.check_output(['ffmpeg','-v','error','-c:v','libvpx-vp9','-i',path,
                         '-vf','alphaextract,scale=54:96','-pix_fmt','gray','-f','rawvideo','-'])
    masks=np.frombuffer(data,dtype=np.uint8).reshape(frames,96,54)
    assert masks[:,48,27].min()>240
    assert np.all(masks[macros]>240)
    assert masks[0,0,0]<10 and masks[-1,0,0]<10  # VP9 alpha quantization
    blank=int(sum(count for _,target,count,_ in shots if not target))
    assert masks[blank-1].mean()>masks[0].mean()*1.5
    print(frames,'silent frames,',int(macros.sum()),'brush frames,',blank,'blank frames')

if __name__=='__main__':check(Path(sys.argv[1]))
