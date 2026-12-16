"""Generate a radial growth field, longitudinal pores and roughness in cm."""
import numpy as np
from scipy.ndimage import map_coordinates
from PIL import Image
def make():
    w,h=1800,3100
    y,x=np.mgrid[0:h,0:w].astype('f')
    x=x*(32/w)-16
    y=27.5-y*(55/h)
    rng=np.random.default_rng(654321)
    def noise(a,b,s,t):
        return map_coordinates(rng.standard_normal((127,91),dtype='f'),[a/s,b/t],order=1,mode='grid-wrap')
    # A solid top made from three staves. Riftsawn edges flank the central crown cut.
    v=y+.104*x
    u=x-.104*y+.05*noise(x,y,5,8)
    edge=(u<-7.6)|(u>5.35)
    z=np.where(u<-7.6,u+1.7,np.where(u>5.35,u-15.5,u)).astype('f')
    v=v+90*(u<-7.6).astype('f')-15*(u>5.35).astype('f')
    z=z+.87*np.sin(v*.128)+.23*noise(u,v,7,12)+.06*noise(u,v,2,4)
    depth=np.where(edge,3.0,7.5).astype('f')+.105*v+.002*v*v+.41*noise(u,v,9,19)
    radius=np.hypot(z+np.where(edge,-5.1,1.1).astype('f'),depth)
    warp=.048*noise(u,v,1.8,2.1)+.011*noise(u,v,.52,1.2)+.009*noise(u,v,.22,.43)
    phase=radius*5.6+noise(radius,v,1.5,68)*1.56+noise(radius,v,.47,84)*.37+warp
    fibre=z+.34*depth+warp*.84
    pore=noise(fibre,v,.021,.28)
    ray=noise(fibre,v,.043,1.26)
    fleck=noise(fibre,v,.014,.071)
    late=np.exp(-((phase%1-.73)/.128)**2)
    early=np.sin(phase*6.283)
    patina=noise(fibre,v,1.2,13)*4+noise(fibre,v,.22,6)*2.6
    patina+=np.where(u<-7.6,4,np.where(u>5.35,-7,2))
    pits=np.clip((pore+.23*fleck-1.02)*1.5,0,1)
    t=patina+2.45*early-6.3*late+ray*7.7+pore*4+fleck*4-16*pits
    t-=np.clip(1-np.minimum(abs(u+7.6),abs(u-5.35))/.022,0,1)*20
    rgb=np.stack([95+t*1.15,61+t*.91,43+t*.72],axis=2)
    def save(n,a):
        Image.fromarray(a.clip(0,255).astype('uint8')).save(n+'.png')
    save('walnut',rgb)
    save('open_grain',165+5*fleck+ray*4+6*pore-48*pits-6*late)
if __name__=='__main__':make()
