"""Mobicat · Palm Salon, a fixed camera painting stage in centimeters."""
import os,sys,json
from pathlib import Path
root=Path(__file__).resolve().parent
exec((root/'base.py').read_text())
from bpy_extras.object_utils import world_to_camera_view
def cube(x,y,z,w,d,h,m,bevel=.12):
    # Direct mesh construction keeps the back bar editable even at high object counts.
    o=mesh("Millwork",[(a*w*.5,b*d*.5,c*h*.5) for c in [-1,1] for b in [-1,1] for a in [-1,1]],
          [(0,2,3,1),(4,5,7,6),(0,1,5,4),(2,6,7,3),(0,4,6,2),(1,3,7,5)],m)
    o.location=(x,y,z)
    for f in o.data.polygons:f.use_smooth=False
    if bevel:
        b=o.modifiers.new("Roundover","BEVEL");b.width=bevel;b.segments=3;b.harden_normals=True
    return o
def rod(a,b,r,m,n=24):
    v=Vector(b)-Vector(a)
    return spin(a,v,[(0,r*.94),(.05,r),(v.length-.05,r),(v.length,r*.94)],m,steps=n)
def ring(loc,r,s,m,axis=(0,0,1)):
    return spin(loc,axis,[(sin(i*tau/12)*s,r+cos(i*tau/12)*s) for i in range(13)],m,steps=72,caps=False)
def orb(p,s,m):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=24,ring_count=12,location=p)
    o=obj(m);o.scale=s
    for f in o.data.polygons:f.use_smooth=True
    return o
def area(p,t,size,e,hue,shape='RECTANGLE'):
    data=bpy.data.lights.new('Studio','AREA');data.shape=shape;data.energy=e;data.color=hue
    data.size=size[0];data.size_y=size[1]
    o=bpy.data.objects.new('Lamp',data);scene.collection.objects.link(o)
    o.location=p;o.rotation_euler=(Vector(t)-Vector(p)).to_track_quat('-Z','Y').to_euler()
    return o
def glow(c,power):
    m=material(c,.28);p=m.node_tree.nodes.get('Principled BSDF')
    p.inputs['Emission Color'].default_value=color(c);p.inputs['Emission Strength'].default_value=power
    return m
def grain(c1,c2,orientation=2,gain=1):
    m=material(c1,.42);tr=m.node_tree;n=tr.nodes;l=tr.links
    tex=n.new('ShaderNodeTexCoord')
    scale=n.new('ShaderNodeVectorMath');scale.operation='MULTIPLY'
    scale.inputs[1].default_value=[gain*(.065 if k==orientation else 1.3) for k in range(3)]
    l.new(tex.outputs['Object'],scale.inputs[0])
    noise=n.new('ShaderNodeTexNoise');noise.inputs['Scale'].default_value=1.25
    noise.inputs['Detail'].default_value=5;noise.inputs['Roughness'].default_value=.64;noise.inputs['Distortion'].default_value=.36
    l.new(scale.outputs[0],noise.inputs[0])
    ramp=n.new('ShaderNodeValToRGB');a,b=ramp.color_ramp.elements
    a.position=.26;a.color=color(c1);b.position=.71;b.color=color(c2)
    l.new(noise.outputs['Fac'],ramp.inputs[0])
    p=n.get('Principled BSDF');l.new(ramp.outputs[0],p.inputs['Base Color'])
    bump=n.new('ShaderNodeBump');bump.inputs['Distance'].default_value=.021;bump.inputs['Strength'].default_value=.26
    l.new(noise.outputs[0],bump.inputs['Height']);l.new(bump.outputs[0],p.inputs['Normal'])
    return m
ft=bpy.data.fonts.load(str(root/'CormorantGaramond_700Bold.ttf'))
def text_obj(s,p,h,m,spacing=1.05):
    f=bpy.data.curves.new('Lettering','FONT');f.body=s;f.font=ft;f.size=h;f.space_character=spacing
    f.align_x='CENTER';f.align_y='CENTER';f.extrude=.06;f.bevel_depth=.025
    o=bpy.data.objects.new('Lettering',f);scene.collection.objects.link(o);o.location=p;o.rotation_euler.x=pi/2
    f.materials.append(m);return o
oak=grain('865032','daa166');oakX=grain('834728','d99e62',0)
wal=grain('281211','7a4027',0);pole=grain('261415','6c3120')
black=material('120f12',.38,.34)
brass=material('c29250',.305,.78,.012);gilt=material('efbd62',.24,.82)
steel=material('cac8c0',.26,.88,.007)
leather=material('53211e',.44,.05,.065)
spruce=material('0b3734',.34,.14,.05)
wall=material('142a2b',.65,0,.075);panel=material('152020',.32)
hot=glow('ffb056',4.8);fil=glow('ffd390',8.5);sign=glow('ffba68',2.25)
teal=glow('42e4c4',2.4)
silk=material('ede1ca',.83,0,.008)
wine=material('511629',.4)
# Group the objects by construction stage so the wall can be edited independently.
assigned={cam}
def group(name):
    if not os.getenv('PAINT_DIR'): return
    parts=[o for o in scene.collection.objects if o not in assigned]
    if not parts:return
    col=bpy.data.collections.get(name)
    if not col:
        col=bpy.data.collections.new(name)
        scene.collection.children.link(col)
    for o in parts:
        col.objects.link(o)
        scene.collection.objects.unlink(o)
# Room shell
cube(0,50,-3,900,830,5,wal)
floor=[grain(a,b,0,.52) for a,b in [('4a2116','9b5e33'),('412016','79401d'),('442616','b2774a')]]
for i in range(28):
    y=-96+i*12.15
    for j in range(-1,2):
        cube(133*j+(i%3-1)*41,y,-.26,132.93,12.08,.59,rnd.choice(floor),.046)
cube(0,248,159,680,12,320,wall)
cube(0,0,321,810,660,12,pole)
for x in [-268,268]:cube(x,16,154,15,520,308,wall)
cube(0,162,50,522,69,100,wal,1)
group('01 Room')
exec((root/'alcove.py').read_text())
group('05 Mobicat neon')
exec((root/'foliage.py').read_text())
group('06 Greenery')
exec((root/'service.py').read_text())
group('09 Carriage clock')
# Studio lamps and bounce from the back bar
area((-84,-105,227),(0,0,130),(92,119),330000,(1,.83,.68))
area((104,-80,162),(0,0,115),(95,128),156000,(.63,.82,1))
area((-111,23,192),(0,0,111),(52,87),122000,(1,.68,.38))
area((101,25,184),(0,0,134),(55,105),171000,(.39,.66,.62))
area((-147,66,215),(-30,175,119),(62,94),111000,(1,.65,.42))
group('10 Studio lights')
exec((root/'easel.py').read_text())
group('11 Easel and materials')
if os.getenv('PAINT_DIR'):exec((root/'rig.py').read_text())
exec((root/'camera.py').read_text())
