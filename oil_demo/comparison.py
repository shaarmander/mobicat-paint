"""Identical camera tracks for MPC5 and MPC6 captures at !40."""
import numpy as np

def ease(t):
    t=np.clip(t,0.,1.)
    return t*t*(3-2*t)

def track(name,rows):
    np.savetxt(name+'.cam',rows,fmt='%.0f %.5f %.5f %.5f %.5f %.5f %.5f')

def orbit(frame,count,start,end):
    return [[frame,*((1-t)*np.array(start)+t*np.array(end))]
            for t in ease(np.linspace(0.,1.,count))]

if __name__=='__main__':
    track('macro',orbit(222,72,[500.33,500,1.23,-14,66,7.55],[500.28,500,1.19,-56,72,7.1]))
    track('separate',[[i,499.38+1.32*ease(t),500,.92+1.12*ease((t-.49)*2),
                      -22-27*ease(t),62+8*ease(t),10.4-2.8*ease(t)] for i,t in zip(range(149,269),np.linspace(0,1,120))])
    track('fluid',orbit(211,48,[500.14,500,.94,-30,67,7.86],[500.14,500,.94,-53,72,7.2])+
          [[i,500.14,500,.94+.53*ease(t),-53,72,7.2] for i,t in zip(range(212,260),np.linspace(0,1,48))])
    xs=[479.3,478.8,479.7,483.4,487.5,492.35,497.8,502.55,506.95,510.1]
    sweep=[]
    for i,t in enumerate(np.linspace(0,1,108)):
        sweep.append([12+i*6,np.interp(t,np.linspace(0,1,len(xs)),xs),500,
                      3.64-1.94*ease(t),-28+2*ease(t),54+12*ease(t),32-18*ease(t)])
    for i,t in enumerate(np.linspace(0,1,72)):
        sweep.append([660+i,510.1+.82*ease(t),500,1.7+.68*ease(t),-26-21*ease(t),66+4*ease(t),14-2*ease(t)])
    track('sweep',sweep)
    track('detail',orbit(667,72,[511.45,500,1.26,-51,68,11.3],[511.45,500,1.26,-3,73,10.4]))
