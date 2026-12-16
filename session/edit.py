import subprocess as sp,sys,json,numpy as np
from PIL import Image,ImageDraw,ImageFont,ImageFilter
from contextlib import ExitStack
from pathlib import Path
sz=3110400
cuts=json.load(open('cuts.json'))
def card():
 im=Image.new('RGBA',(2160,3840));d=ImageDraw.Draw(im)
 font=Path('Inter_700Bold.ttf')
 if not font.exists():font=Path('/usr/share/fonts/truetype/artifacts/inter/Inter_700Bold.ttf')
 ft=ImageFont.truetype(str(font),164)
 for j,(txt,color) in enumerate([('What should we','#fff'),('paint next?','#ffd073')]):
  l,t,r,b=d.textbbox((0,0),txt,font=ft)
  y=641+222*j-111;x=1060
  w=(r-l)//2+58
  d.rounded_rectangle((x-w,y-112,x+w,y+112),radius=38,fill=color)
  d.text((x-(l+r)/2,y-(b+t)/2),txt,font=ft,fill='#19110e',stroke_width=1)
 im=im.resize((1080,1920),Image.Resampling.LANCZOS)
 sh=Image.new('RGBA',im.size)
 sh.putalpha(im.getchannel('A').filter(ImageFilter.GaussianBlur(9)).point(lambda x:int(x*.52)))
 out=Image.new('RGBA',im.size);out.alpha_composite(sh,(0,6));out.alpha_composite(im)
 out.save('end.png')
if len(sys.argv)>1:card();exit()
with ExitStack() as stack:
 def video(name):
  return stack.enter_context(sp.Popen(['ffmpeg','-nostdin','-v','error','-threads','2','-i',name+'.mp4','-threads','1','-pix_fmt','yuv420p','-f','rawvideo','-'],stdout=sp.PIPE))
 def get(s):
  x=s.stdout.read(sz)
  assert len(x)==sz
  return x
 start=sum(b-a for a,b,*q in cuts[:-1])
 hook=stack.enter_context(sp.Popen(['ffmpeg','-nostdin','-v','error','-threads','2','-ss',str((start+1)/30),'-i','micro.mp4','-frames:v','65','-threads','1','-pix_fmt','yuv420p','-f','rawvideo','-'],stdout=sp.PIPE))
 for i in range(65):sys.stdout.buffer.write(get(hook))
 assert hook.wait()==0
 full=video('steady');close=video('micro')
 for i in range(3535):
  b=get(full)
  if any(a<=i<e for a,e,*_ in cuts):b=get(close)
  sys.stdout.buffer.write(b)
 for f in (full,close):assert not f.stdout.read() and f.wait()==0
