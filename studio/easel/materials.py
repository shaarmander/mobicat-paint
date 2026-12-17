from pathlib import Path
from PIL import Image
import numpy as np, json,math,sys
dest=Path('surfaces')
dest.mkdir(exist_ok=True)
(dest/'tools.csv').write_bytes(Path('tools.csv').read_bytes())
rig=np.loadtxt('rig.csv',delimiter=',')
side=math.ceil(math.sqrt(len(rig)))
for src,out,w,h in [('tiles.rgb','passage',400,400),('mix.rgb','mix',336,96)]:
    images=np.memmap(src,mode='r',dtype=np.uint8,shape=(len(rig),h,w,3))
    pic=Image.new('RGB',((w+4)*side,(h+4)*side))
    for i,im in enumerate(images):
        pic.paste(Image.fromarray(np.pad(im,((2,2),(2,2),(0,0)),mode='edge')),((i%side)*(w+4),(i//side)*(h+4)))
    pic.save(dest/(out+'.jpg'),quality=91,subsampling=0)
oil=np.fromfile('finish.oil','u1').reshape(2000,2000,8)
Image.fromarray(oil[:,:,:3]).save(dest/'pigment.png')
n=oil[:,:,4:6].view('i1').astype('f')*.0175
n[:,:,1]*=-1
n=np.dstack([n,np.ones((2000,2000),'f')])
n=n/np.linalg.norm(n,axis=2)[:,:,None]
Image.fromarray(np.uint8(np.clip((n+1)*127.5,0,255))).save(dest/'impasto.png')
Image.fromarray(np.uint8(166-oil[:,:,3].astype('f')*.34+oil[:,:,6]*.1)).save(dest/'rough.png')
(dest/'rig.json').write_text(json.dumps(dict(side=side,rows=rig.tolist())))

(dest/'closing.txt').write_bytes(Path('closing.txt').read_bytes())
