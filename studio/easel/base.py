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
scene.cycles.samples=int(os.getenv("SAMPLES",48))
scene.cycles.use_denoising=False
scene.cycles.max_bounces=3
scene.cycles.diffuse_bounces=1
scene.cycles.glossy_bounces=2
scene.cycles.sample_clamp_indirect=3
scene.cycles.use_adaptive_sampling=True
scene.cycles.adaptive_threshold=.034
scene.render.resolution_x,scene.render.resolution_y=1080,1920
scene.render.resolution_percentage=int(os.getenv("SIZE",100))
scene.view_settings.view_transform='AgX'
scene.view_settings.look='AgX - Medium High Contrast'
scene.render.image_settings.file_format='PNG'
scene.world=bpy.data.worlds.new("Cool fill")
scene.world.use_nodes=True
scene.world.node_tree.nodes['Background'].inputs[0].default_value=(.23,.285,.37,1)
scene.world.node_tree.nodes['Background'].inputs[1].default_value=.055
bpy.ops.object.camera_add(location=(0,0,88.79488))
cam=scene.camera=bpy.context.object
cam.data.sensor_fit='HORIZONTAL'
cam.data.sensor_width=36
cam.data.lens=36*6.4104595/2
cam.data.clip_end=2400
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
