from pathlib import Path
import runpy
runpy.run_path(str(Path(__file__).resolve().parents[1] / "studio/reel15/room/prepare.py"))["prepare"](Path.cwd())
import json
# Only the front matrix is needed. The room plate supplies the background
# and the other five lenses are derived by the renderer at startup.
import struct
with open("cams.bin","wb") as output:
 output.write(struct.pack("<16f",6.4104595184,0,0,0,0,3.6058835983,0,0,0,0,-1.000612378,-1,0,0,3547.96875,3551.795166))
 output.truncate(6*(64+1080*1920*4))
n=sum(1 for _ in open('marks.jsonl')); H=json.load(open('macros.json'))
cuts=json.load(open('cuts.json'))
s='#include <sys/mman.h>\n#include <fcntl.h>\n'+open('../studio/reel15/film.cpp').read().replace('790',str(n)).replace('const int N=6;','const int N=4;').replace('p.data=new U[p.w*p.h];memcpy(p.data,t,p.w*p.h*4);','p.data=(U*)t;')
s=s.replace('auto input=bytes<unsigned char>("paint.bin");auto t=input.data();','int fd=open("paint.bin",O_RDONLY); size_t nbytes=lseek(fd,0,SEEK_END); auto input=(unsigned char*)mmap(nullptr,nbytes,PROT_READ,MAP_SHARED,fd,0);auto t=input;').replace('input.data()+input.size()','input+nbytes')
s=s.replace('stroke(prev,p,2*rad','stroke(prev,p,2.24f*rad')
s=s.replace('struct Meta{int first,samples,cam;};','''// A series of fixed, overhead lenses. Reproject the table only around the outer canvas.
 struct Angle{float x,y,w;};
 Angle view[]={{500,500,1108},{500,478,863},{501,530,399},{738,442,461},{453,277,455},{224,492,412}};
 for(int i=1;i<6;i++){
  auto &cam=camera[i];auto a=view[i];memcpy(cam.m,camera[0].m,64);
  cam.m[15]=a.w*cam.m[0]*.5f;
  cam.m[12]=(500-a.x)*cam.m[0];cam.m[13]=(a.y-500)*cam.m[5];
  for(int j=0;j<S;j++){
   V pt=cam.local(j%W+.5,j/W+.5); V p=camera[0].project(pt);
   cam.bg[j]=camera[0].bg[clamp(int(p.y*.5f),0,H-1)*W+clamp(int(p.x*.5f),0,W-1)];
  }
 }
 struct Meta{int first,samples,cam;};''')
open('film.cpp','w').write(s)
# The same decoded stroke IDs drive the near lens, sound and easel.
marks=list(map(json.loads,open('marks.jsonl')))
settings=[]
for i,cut in zip(H,cuts):
 m=marks[i]
 assert m['tool']=='filbert' and m['load']>0
 sweep=m['shot'] in ('cheek','whisker')
 settings.append('{'+','.join(map(str,cut+[i,int(m['other'] or m['paint'],16),int(sweep)]))+'}')
Path('micro.cpp').write_text(Path('deposition.cpp.in').read_text().replace('SHOT_LIST',','.join(settings)))
