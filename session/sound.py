import numpy as np
from scipy import signal
from scipy.io.wavfile import write
R=32000;N=R*120;lr=np.zeros((N,2),'f');tau=2*np.pi;rng=np.random.default_rng(815)
def time(n):return np.arange(n,dtype='f')/R
def mix(at,s,vol=1,pan=0):
 i=int(round(R*at));n=min(len(s),N-i)
 if n<1:return
 lr[i:i+n,0]+=s[:n]*vol*(1-pan)**.5
 lr[i:i+n,1]+=s[:n]*vol*(1+pan)**.5
def air(n,f,g):
 a=signal.sosfilt(signal.butter(2,[f,g],fs=R,btype='bandpass',output='sos'),rng.standard_normal(n,dtype='f')).astype('f')
 return a/(np.std(a)+.0001)
def fade(t,d):return np.maximum(np.sin(np.pi*t/d),0)**.86
for start,count,macro,w in [[-65,65,1,24],*np.load('times.npy')]:
 if count==1 and rng.random()>.16:continue
 t0=(start+65)/30
 d=count/30+.065
 n=int(R*d);t=time(n)
 s=(air(n,159,819)+.66*air(n,600,2610)+.29*air(n,3200,6400))*fade(t,d)*(.91+.15*np.cos(t*tau*rng.uniform(8,19)))
 s+=1.15*air(n,150,470)*np.exp(-t*42)
 mix(t0,s,.025 if macro else (.004+.000035*w)*min(1,.62+count*.087),rng.uniform(-.4,.4))
for pan in [-.78,.78]:
 t=time(N)
 wind=air(N,68,366)
 env=.52+.11*np.sin(t*.82+pan)+.16*np.sin(.31*t)+.05*np.cos(t*1.62)
 mix(0,(wind+.31*air(N,530,955))*env,.023,pan)
 del wind,t,env
# Quiet sustained fifths and a treble answering phrase
def hz(m):return 440*2**((m-69)/12)
notes=[[36,43,48,51],[32,39,48,55],[34,41,50,53],[31,38,46,55],[36,43,51,55],[39,46,53,58],[34,41,50,57],[32,39,48,55],[36,43,48,50,55]]
for i,chord in enumerate(notes):
 d=18;ifinal=(i==8)
 if ifinal:d=16
 t=time(int(d*R));a=fade(t,d)
 for j,m in enumerate(chord):
  for det in [-1,1]:
   ph=tau*(hz(m)*(1+.0015*det)*t+.052*np.sin(t*2.1+j))+rng.uniform(0,tau)
   wave=np.sin(ph)+.21*np.sin(2*ph)+.084*np.sin(3*ph)+.069*np.sin(5*ph)+.03*np.sin(8*ph)
   mix(13*i,wave*a,.027/(1+.18*j),det*.55)
for when,m in [(0,60),(5,55),(10,51),(15,56),(19.5,60),(23,67),(30,65),(38,62),(45,55),(52,60),(56,63),(62,67),(70,70),(76,65),(83,62),(90,58),(95,56),(100.5,63),(106,60),(112,55),(114.1,60)]:
 t=time(8*R);ph=hz(m)*t*tau
 s=sum(v*np.sin(ph*k)*np.exp(-t*.55*k) for v,k in [(1,1),(.63,1.002),(.24,2.006),(.14,3.01),(.049,5.11)])
 mix(when,s*(1-np.exp(-t*44)),.042,rng.uniform(-.68,.68))
for when in [0,11.33,22.47,38.5,50.72,60.61,71.96,100.7,105.8,114.5]:
 t=time(4*R);mix(when,np.sin(tau*(48*t-4*np.exp(-t*4)))*np.exp(-t*1.89)*(1-np.exp(-t*24)),.108)
for d in [.087,.156,.276,.412,.532,.711,.927,1.143]:
 n=int(d*R); lr[n:]+=lr[:-n,::-1]*.16*np.exp(-d*2.1)
lr[-R*3:]*=np.linspace(1,0,3*R)[:,None];lr[:2600]*=np.linspace(0,1,2600)[:,None]
s=np.tanh(lr*2.83)*.9;assert np.isfinite(s).all()
print(np.abs(s).max(),np.mean(s*s)**.5)
write('mix.wav',R,(s*32767).astype('int16'))
