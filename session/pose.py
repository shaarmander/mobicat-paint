import numpy as np,json,math
from studio.oil import spline
from math import sin,cos,pi
from functools import lru_cache
src=np.fromfile('rig.bin','f').reshape(-1,1630)
data=[json.loads(l) for l in open('marks.jsonl')]
hero=json.load(open('macros.json'))
ref={}
for tool,num,target in [('flat',4,0),('filbert',3,531),('round',2,614),('liner',1,463)]:
 mask=(src[:,2]==num)&(src[:,3]==1)
 ref[tool]=src[np.argmin(np.abs(src[:,0]-target)+np.abs(src[:,1]-.5)+(~mask)*1e6)].copy()
@lru_cache(512)
def path(i):
 return spline(data[i]['path'])[0]
def get(i,t):
 p=path(i)
 x,y,w,_,ux,uy=[np.interp(t,p[:,3],c) for c in p.T]
 return np.array([x-500,500-y,0]),np.array([ux,-uy]),w
def make(i,t,air=None,override=None):
 d=data[i];pos,dr,w=get(i,t);lift=0
 if air is not None:
  dst,_,_=get(i+1,0);k=air*air*(3-2*air);dist=np.linalg.norm(dst-pos)
  pos=pos*(1-k)+dst*k;lift=(12+min(76,dist*.126))*sin(pi*air)
 f=ref[d['tool']].copy()
 strand=f[286:].reshape(112,4,3);bones=f[8:284].reshape(23,3,4)
 time=len(poses)
 yaw=.138*sin(time*.031)+.057*cos(time*.014)+.00044*pos[1]+.041*dr[1]+.061*(t-.5)
 if override is not None:yaw=override+.055*sin(time*.031)+.045*(t-.5)
 bank=tilt=0.
 if "gesture" in d:
  g=d['gesture']
  def interp(key):
   j=int(t>.5)
   a=2*t-j
   return g[key][j]+(g[key][j+1]-g[key][j])*a*a*(3-2*a)
  bank=math.radians(interp('roll'))
  tilt=math.radians(interp('lean')-30)
  pos[:2]+=np.array([dr[1],-dr[0]])*g['offset']*w
  w*=1-.27*abs(sin(bank))
  yaw+=.19*bank
 rot=np.array([[cos(yaw),-sin(yaw),0],[sin(yaw),cos(yaw),0],[0,0,1]])
 if "gesture" in d:
  rot=rot@np.array([[cos(tilt),0,sin(tilt)],[0,1,0],[-sin(tilt),0,cos(tilt)]])
  rot=rot@np.array([[1,0,0],[0,cos(bank),-sin(bank)],[0,sin(bank),cos(bank)]])
 origin=np.array([*f[6:8],0])
 dst=pos+[0,0,lift]
 bones[:,:,3]=(bones[:,:,3]-origin)@rot.T+dst
 bones[:,:,:3]=rot@bones[:,:,:3]
 strand[:]=(strand-origin)@rot.T+dst
 tip=strand[:,3];r=np.ptp(tip[:,:2],axis=0)
 normal=np.array([-dr[1],dr[0]])
 if normal[1]<0:normal*=-1
 offs=tip[:,:2]-tip[:,:2].mean(axis=0)
 a=offs@normal
 if np.ptp(a)<.45*np.linalg.norm(r):a=offs[:,np.argmax(r)]
 base=(a-a.mean())/max(.25,np.ptp(a))
 end=pos[:2]+np.outer(base*.96*w,normal)+np.outer(offs@dr,dr)*min(.24,4/(np.linalg.norm(r)+1))
 delta=end-tip[:,:2]
 for j,k in enumerate((0,.16,.57,1)):
  strand[:,j,:2]+=delta*k
  if j==3:strand[:,j,2]=lift+max(.21,min(4.1,w*.038))+.1
  if j in [1,2]:strand[:,j,:2]-=dr*(w**.5)*.65
 f[0]=i;f[1]=t if air is None else 1;f[4]=int(d['paint'],16);f[6:8]=pos[:2];f[284]=np.clip(w*.053,.32,4.13)
 return f
poses=[];meta=[];cuts=[];onsets=[];shots=[]
def put(c,p):
 meta.append((len(poses),1,c));poses.append(p)
def clip(i):
 h=hero.index(i)
 n=[58,63,65,59,56,61,62,70][h]
 # Let the shaft lead the tip, leaving the new trail in the clear.
 # The long cheek and whisker cross the edges of the macro view.
 lens={
  'bib':(173,60,0,1,-.24),'ear':(134,58,0,1,-.58),
  'cheek':(146,57,.022,.94,.18),'brow':(148,58,0,1,-.32),
  'muzzle':(109,51,0,1,2.93),'nose':(108,49,0,1,.16),
  'iris':(94,51,0,1,.24),'glint':(58,48,0,1,.23),
  'whisker':(89,55,.364,.636,3.47)}
 W,A,a,b,yaw=lens[data[i]['shot']]
 center=get(i,.5)[0]
 if a==0:
  center=.5*(get(i,0)[0]+get(i,1)[0])
 # Retain a margin around native patch edges.
 center[0]=np.clip(center[0],get(i,.5)[0][0]-(95-W/2),get(i,.5)[0][0]+(95-W/2))
 cuts.append((len(meta),len(meta)+n,*[round(q,2) for q in center[:2]],2.0,W,A))
 onsets.append([len(meta),n,1,W*.23])
 for j in range(n):
  # For complete marks allow a few frames to approach, release and examine.
  s=np.clip((j-7)/(n-19),0,1) if a==0 else j/(n-1)
  t=a+(b-a)*(.68*s+.32*s*s*(3-2*s))
  f=make(i,t,override=yaw)
  put(6,f)
if __name__ == '__main__':
 # Each stroke gets at least one contact frame, even during the time lapse.
 from itertools import groupby
 from studio.routing import length
 cams={'Lantern ear':2,'Eyes':1,'Cheeks':4,'Bib':5,'Nose':3}
 weights=[]
 for i,d in enumerate(data):
  travel=0 if i+1==len(data) else math.dist(d['path'][-1][:2],data[i+1]['path'][0][:2])
  weights.append(0 if i in hero else (.7+math.sqrt(length(d)/70)+min(1.2,travel/200)))
 frames=3535-358-sum([58,63,65,59,56,61,62,70])
 extra=frames-len(data)+len(hero)
 counts=np.diff(np.rint(np.r_[0,np.cumsum(weights)]*extra/sum(weights))).astype(int)+1
 for label,indices in groupby(range(len(data)),key=lambda i:data[i]['part']):
  indices=list(indices);cam=cams.get(label,0)
  for k,i in enumerate(indices):
   if i in hero:
    clip(i);continue
   n=counts[i]
   transit=0 if k==len(indices)-1 or n<3 or i+1 in hero else max(1,min(n//3,5))
   m=n-transit
   onsets.append([len(meta),m,0,max(c[2] for c in data[i]['path'])])
   for j in range(m):
    t=(j+.5)/m;put(cam,make(i,.74*t+.26*t*t*(3-2*t)))
   for j in range(transit):put(cam,make(i,1,(j+1)/(transit+1)))
 def hold(cam,dur):
  for j in range(dur):
   f=np.zeros(1630,'f');f[0]=len(data);put(cam,f)
 hold(3,63);hold(4,68);hold(2,62);hold(0,165)
 assert len(meta)==3535
 np.array(poses,'f').tofile('poses.bin');np.array(meta,'i').tofile('meta.bin')
 np.save('times',onsets)
 json.dump(cuts,open('cuts.json','w'))
