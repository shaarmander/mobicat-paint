"""Build a self-contained lighting inspector from the final easel exposure."""
import numpy as np, io, base64, re
from pathlib import Path
from PIL import Image
root=Path(__file__).resolve().parent
def uri(im,kind='png'):
    stream=io.BytesIO()
    im.save(stream,kind,quality=96,compress_level=3)
    return 'data:image/'+kind+';base64,'+base64.b64encode(stream.getvalue()).decode()
t=Path(root/'preview.html').read_text()
shader=re.sub(r'(?<=[0-9])f\b','',Path(root/'oil.glsl').read_text())
M=np.r_[np.loadtxt('hero.matrix')[:8],1].reshape(3,3)
s=t.replace('__SHADER__',shader).replace('__MATRIX__',','.join('%.11e'%v for v in M.T.flat))
maps=np.fromfile('finish.oil','u1').reshape(2000,2000,8)
maps[:,:,4:6]^=128
s=s.replace('__ROOM__',uri(Image.open('room.ppm'),'jpeg'))
s=s.replace('__COLOR__',uri(Image.fromarray(maps[:,:,:4])))
s=s.replace('__NORMAL__',uri(Image.fromarray(maps[:,:,4:])))
Path('Amberlight-Light.html').write_text(s)
