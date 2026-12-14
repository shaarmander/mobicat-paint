from pathlib import Path
import numpy as np
def ease(u):
 u=np.clip(u,0,1); return u*u*(3-2*u)
def track(n,rows):
 np.savetxt(n+'.cam',rows,fmt='%.0f %.4f %.4f %.4f %.4f %.4f %.4f')
def smooth(a):
 return np.convolve(np.pad(a,6,mode='edge'),np.hanning(13)/6,'valid')
if __name__=='__main__':
 a=np.loadtxt('oil.data');x=smooth(a[:,2]); y=smooth(a[:,3])
 mixed=[];focus=[]
 for j,i in enumerate(a[:,0]):
    u=j/(len(a)-1)
    mixed.append([i,x[j]-4,y[j]+.1,3.5,-25+38*ease(u),58-14*np.sin(np.pi*u)**4,40])
    if 33<=i<=131:
        v=(i-33)/98
        focus.append([i,x[j]+.6,y[j],5.6,-24-22*np.sin(v*3.14),55+11*ease(v),32-5*ease(v)])
 track('mixed',mixed)
 track('focus',focus)
 a=np.loadtxt('pull.data')
 x=smooth(a[:,2]); y=smooth(a[:,3])
 lifting=[]
 for j,i in enumerate(range(12,633,4)):
    u=j/155
    lifting.append([i,x[i-10]-.9,y[i-10],4.8-3*ease(u),-31+28*ease(u),50+11*ease(u),37-16*ease(u)])
 for i in range(633,720):
    u=(i-633)/86
    lifting.append([i,x[i-10]-.9,y[i-10],1.8+1.8*ease(u),-3-24*ease(u),61+6*ease(u),21-6*np.sin(np.pi*u)])
 for i in range(54):
    u=i/53
    lifting.append([772,509-9*ease(u),500,.45,-32+23*ease(u),56-7*ease(u),22+30*ease(u)])
 track('lifting',lifting)
 if Path('c32.data').exists():
    a=np.loadtxt('c32.data')
    rows=[]
    for j,row in enumerate(a):
        u=j/(len(a)-1)
        rows.append([row[0],row[2]-.7,500,1.3,-26+37*ease(u),49+7*ease(u),15.2])
    track('grid',rows)
 arc=[]; rise=[]
 for j in range(47):
    u=ease(j/46)
    arc.append([222,500.1,500,1.35,14-63*u,50+18*u,17-8.3*u])
 for j in range(120):
    u=j/119
    i=j+148
    rise.append([i,499+1.62*ease(u),500,1+1.4*ease((u-.5)/.5),-27-28*ease(u),57+10*ease(u),12-3*ease(u)])
 track('orbit',arc)
 track('rise',rise)
