"""Original 19-bar cue for the Mobicat easel. Rhodes-style bells, upright and brushed kit."""
import json,sys
short="short" in sys.argv[1:]
from pathlib import Path
import numpy as np
from scipy.signal import butter,sosfilt
from scipy.io.wavfile import write
R=44100
N=(990 if short else 1440 if "studio" in sys.argv else 1710)*R//24
rng=np.random.default_rng(5080)
u=rng.uniform
tau=np.pi*2
music=np.zeros((N,2))
def place(start,x,vol,pan=0):
    i=round(start*R)
    n=min(len(x),len(music)-i)
    if i<0 or n<=0:return
    music[i:i+n,0]+=x[:n]*vol*np.sqrt(1-pan)
    music[i:i+n,1]+=x[:n]*vol*np.sqrt(1+pan)
def secs(d):return np.arange(int(R*d))/R
def noise(t,f,g):
    s=sosfilt(butter(2,[f,g],fs=R,btype='bandpass',output='sos'),rng.normal(size=len(t)))
    return s/max(1e-6,s.std())
def hz(m):return 440*2**((m-69)/12)
def key(beat,m,dyn,d,pan):
    t=secs(d+.89);a=hz(m)*tau*t
    velvet=(1-np.exp(-t*150))*np.exp(-np.maximum(t-d,0)*8.8)
    v=np.sin(a+.27*np.exp(-t*3)*np.sin(2.005*a))+.21*np.sin(2*a+.08*np.sin(4*a))*np.exp(-t*2)
    v+=.28*np.sin(.9987*a)+.155*np.sin(3.009*a)*np.exp(-t*4)+.065*np.sin(6.01*a)*np.exp(-t*6)
    v+=.1*noise(t,900,2700)*np.exp(-t*111)
    place(.9375*beat,v*velvet*np.exp(-t*.83)*(.9+.1*np.cos(tau*3.5*t)),dyn,pan)
def bass(beat,m,gain,d):
    t=secs(d+.5);a=hz(m)*tau*(t+.00062*(1-np.exp(-t*43)))
    p=np.sin(a)+.63*np.sin(a*2.003)*np.exp(-1.9*t)+.32*np.sin(3.015*a)*np.exp(-t*4)+.2*np.sin(4*a)*np.exp(-5*t)
    p+=noise(t,180,1050)*np.exp(-t*53)*.17
    amp=np.exp(-t*1.85)*(1-np.exp(-t*107))*np.exp(-np.maximum(t-d,0)*15)
    place(.9375*beat,p*amp,.156*gain,-.06)
# D minor to a descending ii–V turnaround, then back to D minor 6/9.
changes=[
 (38,[53,57,60,64],33,37),(37,[55,58,61,64],33,34),
 (36,[52,55,59,62],31,32),(35,[51,54,57,62],30,32),
 (34,[50,53,57,60],41,35),(33,[49,55,58,65],40,39),
 (38,[53,57,60,64],33,34),(31,[53,57,59,64],38,37),
 (36,[52,55,59,62],43,41),(29,[52,55,57,60],36,35),
 (34,[50,53,57,60],41,35),(39,[49,55,58,62],34,39),
 (40,[55,58,62,65],34,32),(33,[55,58,61,65],40,37),
 (38,[53,57,59,64],33,37),(38,[53,57,59,64],33,38)]
if short:changes=changes[:6]+changes[-5:]
for i,(root,chord,fifth,walk) in enumerate(changes):
    beat=i*4
    bass(beat,root,1,.99)
    if i<len(changes)-1:
        bass(beat+2,fifth,.82,.62)
        if i%2 or i in (4,10):bass(beat+3.12,walk,.69,.48)
    for j,n in enumerate(chord):
        key(beat+.038*j,n,u(.048,.062),2.45 if i==len(changes)-1 else u(1,1.54),-.28+.083*j)
        if i%4 in (0,2) and i<len(changes)-2:key(beat+2.61+.016*j,n,.031,.48,-.19)
    if i==len(changes)-1:continue
    for k in range(4):
        t=secs(.94)
        s=noise(t,3100,9200)*np.exp(-t*9)+.46*noise(t,6500,12300)*np.exp(-t*4)
        place((beat+k)*.9375,s,.006 if k%2 else .004,.38)
        if k%2:
            t=secs(.43)
            place((beat+k+.012)*.9375,(noise(t,900,4400)+.44*np.sin(191*tau*t))*np.exp(-t*14),.015,-.23)
            place((beat+k+.66)*.9375,noise(t,4300,13000)*np.exp(-t*18),.005,.29)
        else:
            t=secs(.48)
            place((beat+k)*.9375,np.sin(tau*(61*t+.87*(1-np.exp(-t*27))))*np.exp(-t*10),.075)
    t=secs(3.73)
    place(beat*.9375,noise(t,1000,5900)*np.sin(t*np.pi/3.73)**.48*(.65-.33*np.cos(tau*t/.75)),.0045,-.4)
melody=[(.66,69),(1.68,72),(2,76),(3.66,74),(4,73),(5.66,69),(6,67),(8,64),(9.66,67),(10,71),(11,74),(13.66,72),(14,69),
 (16,65),(17,69),(18.66,72),(19,77),(21,76),(21.63,73),(22,70),(23,69),(24,64),(25.64,65),(26,69),(28.68,71),(29,69),(30,67),
 (32,64),(33.63,67),(34,71),(35.62,74),(36,76),(37.67,72),(38,69),(40,65),(41,69),(42.6,72),(43,77),(44,79),(45,77),(46,74),
 (48,70),(49.66,69),(50,67),(52,65),(53.67,61),(54,64),(55,69),(56,74),(57.64,72),(58,69),(59,64),(60,62),(60.09,69),(60.20,76)]
if short:melody=[p for p in melody if p[0]<24]+[(b-20,m) for b,m in melody if b>=44]
for i,(beat,m) in enumerate(melody):
    d=melody[i+1][0]-beat if i<len(melody)-3 else 3
    key(beat+.019,m,.083 if d>.46 else .055,min(2,d*.67),.26)
# A soft three-bar tag follows the final camera move, with space for the last chord.
for beat,root,notes in [(64,34,[53,57,60,62]),(68,33,[55,58,61,65]),(72,38,[53,57,59,64])]:
    bass(beat,root,.68,1.85)
    for j,n in enumerate(notes):
        key(beat+j*.053,n,.042,2.80,-.31+.115*j)
    if beat!=72:
        t=secs(3.68)
        place(beat*.9375,noise(t,1150,5650)*np.sin(np.pi*t/3.68)**.62,.0034,-.24)
for beat,n,duration in [(64.62,69,.56),(65.5,72,.51),(66,76,1.28),(68,73,.86),
                        (69.55,70,.48),(70.07,69,.66),(71,64,.68),(72,62,2.75),(72.19,76,2.52)]:
    key(beat,n,.060,duration,.20)
for pan in [-.5,.5]:
    t=secs(N/R)
    place(0,noise(t,92,710)*(.68+.12*np.cos(t*1.5)),.0025,pan)
for start,duration,_ in json.loads(Path('short-inserts.json' if short else 'inserts.json').read_text()):
    d=duration/24;t=secs(d)
    swish=noise(t,170,690)+.55*noise(t,750,3600)+.24*noise(t,4800,8600)
    place(start/24,swish*np.sin(np.pi*t/d)**.65*(1+.15*np.cos(57*t))*.016,.92,u(-.15,.15))
for delay,amp in [(.014,.052),(.039,.082),(.077,.07),(.139,.06),(.235,.055),(.348,.044),(.547,.028)]:
    n=round(delay*R);music[n:]+=amp*music[:-n,::-1]
music[-int(R*1.54):]*=np.linspace(1,0,int(R*1.54))[:,None]
music[:1300]*=np.linspace(0,1,1300)[:,None]
mix=np.tanh(music*1.89)*.96
print("mix RMS",np.sqrt(np.mean(mix**2)), "peak",np.abs(mix).max())
write("short.wav" if short else "midnight.wav",R,(mix*32767).astype('int16'))
