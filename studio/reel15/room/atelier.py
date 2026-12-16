"""Cycles lighting rig for Mobicat Paint. Geometry in centimeters."""
import bpy, os, sys, math, random
from math import pi,sin,cos,exp,tau
from mathutils import Vector
from pathlib import Path
root=Path(__file__).resolve().parent
os.chdir(root)
bpy.ops.wm.read_factory_settings(use_empty=True)
scene=bpy.context.scene
scene.render.engine='CYCLES'
scene.cycles.samples=int(os.getenv("SAMPLES",160))
scene.cycles.use_denoising=False
scene.cycles.max_bounces=5
scene.cycles.diffuse_bounces=2
scene.cycles.glossy_bounces=3
scene.cycles.sample_clamp_indirect=3
scene.cycles.use_adaptive_sampling=True
scene.cycles.adaptive_threshold=.010
scene.render.resolution_x,scene.render.resolution_y=1080,1920
scene.render.resolution_percentage=int(os.getenv("SIZE",100))
scene.view_settings.view_transform='AgX'
scene.view_settings.look='AgX - Medium High Contrast'
scene.render.image_settings.file_format='PNG'
scene.world=bpy.data.worlds.new("Cool fill")
scene.world.use_nodes=True
scene.world.node_tree.nodes['Background'].inputs[0].default_value=(.23,.285,.37,1)
scene.world.node_tree.nodes['Background'].inputs[1].default_value=.35
bpy.ops.object.camera_add(location=(0,0,88.79488))
cam=scene.camera=bpy.context.object
cam.data.sensor_fit='HORIZONTAL'
cam.data.sensor_width=36
cam.data.lens=36*6.4104595/2
cam.data.clip_end=350
rnd=random.Random(2603)
u=rnd.uniform
def color(c):
    return tuple(((x/255+.055)/1.055)**2.4 for x in bytes.fromhex(c))+(1,)
def material(c,r=.45,metal=0,bump=0):
    m=bpy.data.materials.new(c)
    m.use_nodes=True
    n=m.node_tree.nodes
    l=m.node_tree.links
    p=n.get('Principled BSDF')
    p.inputs['Base Color'].default_value=color(c)
    p.inputs['Metallic'].default_value=metal
    p.inputs['Roughness'].default_value=r
    if bump:
        a=n.new('ShaderNodeTexNoise')
        a.inputs['Scale'].default_value=21
        a.inputs['Detail'].default_value=3
        b=n.new('ShaderNodeBump')
        b.inputs['Distance'].default_value=bump
        b.inputs['Strength'].default_value=.36
        l.new(a.outputs['Fac'],b.inputs['Height']);l.new(b.outputs[0],p.inputs['Normal'])
    return m
def obj(m,bev=0):
    o=bpy.context.object;o.data.materials.append(m)
    if bev:
        d=o.modifiers.new('Worn edge','BEVEL');d.width=bev;d.segments=4
        o.modifiers.new('Normals','WEIGHTED_NORMAL')
    return o
def box(center,size,m,bev=0):
    bpy.ops.mesh.primitive_cube_add(size=1,location=center)
    o=obj(m,bev);o.dimensions=size
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    return o
def mesh(name,vs,fs,m):
    geo=bpy.data.meshes.new(name)
    geo.from_pydata(vs,[],fs)
    geo.update()
    o=bpy.data.objects.new(name,geo)
    scene.collection.objects.link(o)
    geo.materials.append(m)
    for f in geo.polygons:f.use_smooth=True
    return o
def spin(origin,axis,profile,m,b=1,twist=None,steps=72,caps=True):
    # Profile runs from the rear face to the front, along a local axis.
    vs=[];fs=[]
    axis=Vector(axis).normalized()
    X=Vector((-axis.y,axis.x,0)).normalized() if axis.z<.99 else Vector((1,0,0))
    Y=axis.cross(X)
    for i,(d,r) in enumerate(profile):
        for j in range(steps):
            a=j*tau/steps
            x,y,z=r*cos(a),r*b*sin(a),d
            if twist:x,y,z=twist(x,y,z,a)
            vs.append(Vector(origin)+x*X+y*Y+z*axis)
            if i:
                k=(i-1)*steps+j
                q=(i-1)*steps+(j+1)%steps
                fs.append((k,q,q+steps,k+steps))
    if caps:fs+=[tuple(reversed(range(steps))),tuple(range(len(vs)-steps,len(vs)))]
    return mesh('Turned',vs,fs,m)
def thread(lines,m,width):
    c=bpy.data.curves.new('Fibres','CURVE')
    c.dimensions='3D';c.bevel_depth=width;c.bevel_resolution=0
    for line in lines:
        path=c.splines.new('POLY')
        path.points.add(len(line)-1)
        for p,(v,r) in zip(path.points,line):
            p.co=(*v,1);p.radius=r
    o=bpy.data.objects.new('Fibres',c);scene.collection.objects.link(o)
    c.materials.append(m)
# Open-pored satin walnut. Vary sheen along the grain.
wood=material('805335',.53)
tree=wood.node_tree;n=tree.nodes;p=n.get('Principled BSDF')
def tex(name):
    t=n.new('ShaderNodeTexImage');t.image=bpy.data.images.load(str(root/(name+'.png')))
    return t
t=tex('walnut')
tree.links.new(t.outputs[0],p.inputs['Base Color'])
t=tex('open_grain');t.image.colorspace_settings.name='Non-Color'
b=n.new('ShaderNodeBump');b.inputs['Strength'].default_value=.39;b.inputs['Distance'].default_value=.019
tree.links.new(t.outputs[0],b.inputs['Height']);tree.links.new(b.outputs[0],p.inputs['Normal'])
tree.links.new(t.outputs[0],p.inputs['Roughness'])
floor=-1.18
bpy.ops.mesh.primitive_plane_add(size=1,location=(0,0,floor))
o=obj(wood);o.dimensions=(32,55,0)
box((0,0,floor-1),(130,135,2-.001),material('624133'))
linen=material('d8c7a8',.8,0,.017)
box((0,0,floor/2),(25.03,25.03,-floor),linen,.064)
# A broad north window, its mullions and a warm bounce card.
def light(pos,target,size,power,hue):
    bpy.ops.object.light_add(type='AREA',location=pos)
    o=bpy.context.object;o.data.shape='RECTANGLE'
    o.data.size,o.data.size_y=size;o.data.energy=power;o.data.color=hue
    o.rotation_euler=(Vector(target)-Vector(pos)).to_track_quat('-Z','Y').to_euler()
    return o
light((-20,16,36),(1,2,0),(24,29),21800,(1,.921,.795))
light((27,-3,24),(0,0,0),(23,40),5300,(.71,.846,1))
light((-3,0,49),(0,1,0),(17,28),1700,(.96,.97,1)).visible_camera=False
wall=material('453425')
box((-37,-6,17),(1,86,36),wall)
box((36,0,16),(1,80,34),material('c6b9a9'))
# Hand-finished brushes resting at the top of the desk.
nickel=material('cfcbc1',.245,.97,.003)
brass=material('d8a35c',.26,.92,.004)
dark=material('181619',.43)
def brush(x,y,angle,w,length,handle,metal,hair,flat):
    axis=Vector((cos(angle),sin(angle),0));side=Vector((-axis.y,axis.x,0))
    h=w*flat
    o=Vector((x,y,floor+h+.008))
    spin(o,axis,[(-21,.055),(-19,h*.63),(-11,h*.85),(-6,h),(-3,h*.93),(-2,h*.8)],material(handle,.235))
    for d in [-4.85,-4.64]:
        spin(o,axis,[(d,h),(d+.07,h)],brass)
    spin(o,axis,[(-3.8,h*.92),(-3.75,h),(-3.43,h),(-3.41,h*.91),(-3.35,h*.91),(-3.31,h),(-3.18,h),(-3.16,h*.93),(-3.10,h*.93),(-3.06,h),(-2.85,h),(-1.52,h),(-.18,h*.99),(0,h*.96)],metal)
    # Pressed end of the ferrule.
    spin(o,axis,[(-1.5,h*.97),(-1.27,w*.78),(-.21,w*.99),(-.04,w),(.015,w*.98)],metal,flat)
    def fade(t):return (1-.12*t-.845*t**(8 if flat<.7 else 2.2))
    profile=[(length*i/20,w*.96*fade(i/20)) for i in range(21)]
    spin(o,axis,profile,material(hair[0],.62),flat)
    for shade in hair:
        lines=[]
        for j in range(110):
            a=u(0,pi);q=u(.92,1.065);l=length*u(.904,1.062)
            drift=u(-.22,.22)
            line=[]
            for i in range(9):
                t=i/8;r=w*q*fade(t)
                pos=o+axis*(l*t)+side*(r*cos(a)+w*t*t*drift)+Vector((0,0,r*flat*sin(a)))
                line.append((pos,1-.83*t*t*t))
            lines.append(line)
        thread(lines,material(shade,.63),.009)
brush(-3.2,15.06,-.17,.61,2.39,'124943',nickel,['723c21','9b5d34','c2804c','e19553'],.64)
brush(-1.23,17.15,-.196,.28,2.34,'512625',brass,['602a11','914622','b87343'],1)
brush(-4.6,19.81,-.115,.48,2.56,'211c1b',nickel,['ad7842','e0af77','dda876','f5dfad'],.81)
# Glazed ceramic palette with twisted peaks of paint.
ceramic=material('d9ccb1',.29,0,.012)
pc=(11.28,22.85,floor)
spin(pc,(0,0,1),[(0,5.8),(.1,6.05),(.47,7.03),(.73,7.15),(.86,7.08),(.89,6.98),(.79,6.87),(.39,6.41),(.28,5.4),(.27,.01)],ceramic,steps=160)
spin(pc,(0,0,1),[(.795,6.88),(.835,6.91)],material('82755a',.255),steps=160,caps=False)
def oil(x,y,c,sz,a):
    m=material(c,.28,0,.02)
    # Asymmetric drag, a ridge where the knife turned, then a small lifted tip.
    def curl(i,j,k,t):
        fac=sz*(.84+.12*sin(t*3+1.9*k+a)+.085*sin(5*t-2.3*k)+.036*sin(13*t-3*k))
        return (i*fac+.83*k*k*cos(a),j*fac+.61*k*k*sin(a),
                k*sz*(.75+.20*cos(t+a+.4)+.12*sin(4*t+a+k*4)+.037*sin(13*t+6*k))+.02)
    spin((x,y,floor+.277),(0,0,1),[(-.02,.51),(.05,.81),(.18,.76),(.24,.61),(.32,.59),(.4,.53),(.51,.42),(.57,.29),(.63,.16),(.69,.07),(.75,.005)],m,.89,curl)
    for k in range(3):
        phi=a+u(.3,3)
        spin((x+sz*.38*cos(phi),y+sz*.37*sin(phi),floor+.28),(0,0,1),
             [(-.07,.3),(.03,.45),(.13,.43),(.17,.35),(.2,.26),(.24,.15),(.27,.07),(.31,.01)],m,.7,curl)
for x,y,c,w in [(6.23,22.8,'1d242e',1.11),(6.67,20.33,'193b65',1.07),(8.05,18.77,'9f2c19',1.19),(10.35,17.88,'e48d13',1.0),(12.77,17.97,'fff3cc',1.16)]:
    oil(x,y,c,w*1.28,u(0,6))
# A weighty, brass-rimmed brush cup with a dark surface and studio reflections.
cup=(-11.2,-21.77,floor)
patina=material('875238',.34,.8,.028)
spin(cup,(0,0,1),[(0,2.91),(.14,3.11),(.35,3.16),(4.1,3.17),(4.2,3.24),(4.41,3.27),(4.48,3.2),(4.44,3.09),(4.25,3.07),(.24,2.95),(.24,.01)],patina,steps=136)
spin(cup,(0,0,1),[(4.23,3.255),(4.36,3.31),(4.46,3.26),(4.51,3.17),(4.47,3.07),(4.29,3.05)],brass,steps=136,caps=False)
liquid=material('382018',.18,.36)
spin(cup,(0,0,1),[(2.8,3.08),(3.08,3.08),(3,3.01),(2.986,2.91),(2.981,.01)],liquid,steps=152)
# Palette knife resting near the back of the bench, with a bent tang.
origin=Vector((7.6,-19.45,floor+.50))
dir=Vector((.898,-.44,0));cross=Vector((.44,.898,0))
def xy(x,y,z):return origin+x*dir+y*cross+Vector((0,0,z))
spin(origin,dir,[(0,.24),(.2,.30),(2.1,.45),(5,.68),(9,.65),(12,.43),(13,.10)],material('532218',.31,0,.005),.735)
spin(origin,dir,[(-.08,.24),(0,.33),(.95,.37),(1.03,.36)],brass,.9)
for x,z0 in [(2,.325),(5.9,.49)]:
    spin(xy(x,0,z0),(0,0,1),[(-.07,.097),(.009,.097),(.021,.081)],brass)
thread([[(xy(.1,0,0),1),(xy(-.87,0,-.014),1),(xy(-1.28,0,-.1),.93),(xy(-1.85,0,-.421),.82),(xy(-2.43,0,-.447),.62)]],nickel,.14)
blade=material("b4b5af",.32,.83,.008)
profiles=[(-2.1,.055),(-2.12,.5),(-2.23,.77),(-2.41,.86),(-2.63,.86),(-4.3,.67),(-6.96,.295),(-7.32,.14),(-7.47,.025)]
vs=[];fs=[]
for i,(x,w) in enumerate(profiles):
    for j in range(9):
        v=(j-4)*.25
        vs.append(xy(x,v*w,-.455-.026*v*v+.015*sin(x*2)+.016*v))
        if i*j:
            k=i*9+j
            fs.append((k-10,k-9,k,k-1))
o=mesh('Forged blade',vs,fs,blade)
o.modifiers.new('Edge','SOLIDIFY').thickness=.037
d=o.modifiers.new('Roll','BEVEL');d.width=.016;d.segments=3
# A few broken scuffs, running with the grain.
scratch=[]
for j in range(41):
    x,y=u(-14,14),u(-24,24)
    if -12.6<y<12.6:continue
    l=u(.32,3.8);dx=u(-.4,.6)
    scratch.append([(Vector((x+dx*t,y+t*l,floor+.001)),.13+.68*sin(t*pi)) for t in (0,.3,.58,.78,1)])
thread(scratch,material('865837',.74),.007)

# The reflection of a high clerestory in the liquid and polished steel.
strip=light((-18,-29,31),cup,(2.6,11),750,(1,.83,.63))
strip.rotation_euler.rotate_axis('Z',-.6)
scene.render.filepath=str(root/os.getenv('OUTPUT','atelier.png'))
if os.getenv('SAVE_BLEND'):
    bpy.ops.file.pack_all()
    bpy.ops.wm.save_as_mainfile(filepath=str(root/"Walnut.blend"),compress=True)
if not os.getenv('LAYOUT_ONLY'):
    bpy.ops.render.render(write_still=True)
