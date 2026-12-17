"""Bake the exposure timeline into ordinary Blender materials and transforms."""
data=Path(os.environ['PAINT_DIR']).resolve()
info=json.loads((data/'rig.json').read_text())
side=info['side'];rows=info['rows']
finish_frame=1+int((data/'closing.txt').read_text().splitlines()[-1].split()[0])
scene.frame_start=1;scene.frame_end=finish_frame;scene.render.fps=24
scene.unit_settings.system='METRIC';scene.unit_settings.scale_length=.01
def held(id):
    if id.animation_data:
        for curve in id.animation_data.action.fcurves:
            for key in curve.keyframe_points:key.interpolation='CONSTANT'
def quad(name,pts,m):
    obj=mesh(name,pts,[(0,1,2,3)],m)
    uv=obj.data.uv_layers.new()
    for i,t in enumerate(((0,0),(1,0),(1,1),(0,1))):uv.data[i].uv=t
    return obj
def frame_material(name,main):
    m=material('b89778',.37)
    m.name=name
    tree=m.node_tree;nodes=tree.nodes;link=tree.links.new
    p=nodes.get('Principled BSDF');p.location=(340,20)
    nodes.get('Material Output').location=(660,20)
    def node(what,x,y):
        a=nodes.new('ShaderNode'+what);a.location=(x,y);return a
    def pic(file,x,y,raw=False):
        a=node('TexImage',x,y);a.image=bpy.data.images.load(str(data/file))
        if raw:a.image.colorspace_settings.name='Non-Color'
        a.extension='EXTEND'
        return a
    width,height=(400,400) if main else (336,96)
    uv=node('TexCoord',-1310,380);scale=node('VectorMath',-1100,390);scale.operation='MULTIPLY'
    link(uv.outputs['UV'],scale.inputs[0])
    scale.inputs[1].default_value=(width/(width+4)/side,height/(height+4)/side,1)
    offset=node('VectorMath',-884,385);offset.operation='ADD';link(scale.outputs[0],offset.inputs[0])
    for i,(f,*_) in enumerate(rows):
        offset.inputs[1].default_value=((i%side+2/(width+4))/side,(side-1-i//side+2/(height+4))/side,0)
        offset.inputs[1].keyframe_insert('default_value',frame=f)
    atlas=pic('passage.jpg' if main else 'mix.jpg',-641,425)
    link(offset.outputs[0],atlas.inputs['Vector'])
    if main:
        last=pic('pigment.png',-635,100)
        mix=node('MixRGB',-314,267)
        link(atlas.outputs[0],mix.inputs[1]);link(last.outputs[0],mix.inputs[2])
        normal=pic('impasto.png',-631,-210,True)
        tangent=node('NormalMap',-120,-214)
        link(normal.outputs[0],tangent.inputs['Color']);link(tangent.outputs[0],p.inputs['Normal'])
        rough=pic('rough.png',-630,-536,True)
        link(rough.outputs[0],p.inputs['Roughness'])
        for frame,v in [(1,0),(rows[-1][0],1)]:
            mix.inputs[0].default_value=v;mix.inputs[0].keyframe_insert('default_value',frame=frame)
            tangent.inputs[0].default_value=v*.72;tangent.inputs[0].keyframe_insert('default_value',frame=frame)
        gamma=node('Gamma',12,244)
        gamma.inputs[1].default_value=1.16
        link(mix.outputs[0],gamma.inputs[0]);link(gamma.outputs[0],p.inputs['Base Color'])
    else:
        link(atlas.outputs[0],p.inputs['Base Color'])
        bump=node('Bump',-23,-50);bump.inputs['Distance'].default_value=.16;bump.inputs['Strength'].default_value=.31
        link(atlas.outputs[0],bump.inputs['Height']);link(bump.outputs[0],p.inputs['Normal'])
    held(tree)
    return m
face=quad('Oil • simulated surface',[(-51,0,-51.225),(51,0,-51.225),(51,0,51.225),(-51,0,51.225)],frame_material('Oil • exposure timeline',True))
face.parent=panel;face.location=(0,-1.599,0)
panel.name='Stretched canvas'
quad('Glass • mixed paint',[(-42,-43,57.423),(42,-43,57.423),(42,-19,57.423),(-42,-19,57.423)],frame_material('Palette • mixtures',False))
def pivot(name,loc):
    o=bpy.data.objects.new(name,None);scene.collection.objects.link(o);o.location=loc
    return o
knife=pivot('Rosewood palette knife',(0,0,0))
blade=mesh('Blade',[(-13.9,0,.09),(-8.1,-1.76,.13),(-1,-.41,.23),(-1,.41,.23),(-8.1,1.76,.13)],[(0,1,2,3,4)],steel)
blade.parent=knife
blade.modifiers.new('Blade thickness','SOLIDIFY').thickness=.07
rod((-1,0,.21),(2.7,0,1.1),.33,brass).parent=knife
spin((2.6,0,1.1),(1,0,0),[(0,.68),(1,.95),(7,1.05),(13,1.21),(14.2,.81),(14.6,.12)],pole).parent=knife
spin((2.5,0,1.1),(1,0,0),[(0,.8),(.42,.98),(1.2,1)],brass).parent=knife
for f,lens,n,x,y,angle in rows:
    knife.location=(-42+x*.1,-19-y*.1,57.47)
    knife.rotation_euler.z=-angle
    knife.keyframe_insert('location',frame=f);knife.keyframe_insert('rotation_euler',frame=f)
held(knife)
# Export the same measured tube positions, detached cap poses and roll lengths.
import csv
supply={}
foil=material('c6bfb0',.34,.62)
graphite=material('31251f',.45)
def place(part,f,point,axis,stretch=1):
    x,y,z=point
    part.location=(x*.1-42,-19-y*.1,57.60+z*.1)
    part.rotation_mode='QUATERNION'
    part.rotation_quaternion=Vector((axis[0],-axis[1],axis[2])).to_track_quat('Z','Y')
    part.scale.z=stretch
    for key in ('location','rotation_quaternion','scale'):
        part.keyframe_insert(key,frame=f)
with (data/'tools.csv').open() as log:
    for row in csv.reader(log):
        f,k,col,length,*v=map(float,row)
        if k not in supply:
            body=pivot('Crimped paint tube',(0,0,0))
            lid=pivot('Ribbed cap',(0,0,0))
            pigment=material(f'{int(col):06x}',.35)
            def section(parent,profile,mat):
                spin((0,0,0),(0,0,1),profile,mat,steps=32).parent=parent
            section(body,[(0,.72),(1.26,.8),(2.3,1.91),(8.2,1.92)],foil)
            section(body,[(3,1.97),(5.9,1.97)],pigment)
            section(body,[(6,1.93),(8.4,1.94)],silk)
            spin((0,0,0),(0,0,1),[(8.4,1.95),(10,2.1),(12,2.31)],foil,
                 twist=lambda a,b,d,t:(a,b*max(.09,(12-d)/3.6),d)).parent=body
            cube(0,0,12,4.92,.6,.52,foil).parent=body
            section(lid,[(0,1.08),(.1,1.21),(1.5,1.16),(1.6,1.02)],graphite)
            supply[k]=(body,lid)
        body,lid=supply[k]
        place(body,f,v[0:3],v[3:6],length/120)
        place(lid,f,v[6:9],v[9:12])
for body,lid in supply.values():
    held(body);held(lid)
group('12 Animated paint and palette')
for name,duration,reach,width,y in [('Hours',720,5.96,.59,115.25),('Minutes',60,8.41,.48,114.88)]:
    hand=pivot('Clock • '+name,(-97,y,121.3))
    rod((0,0,-1.24),(0,0,reach),width,black).parent=hand
    for f,_,_,_,_,_ in rows:
        hand.rotation_euler.y=tau*(492+(f-1)*126/1345)/duration
        hand.keyframe_insert('rotation_euler',frame=f)
    held(hand)
rod((-97,115.5,121.3),(-97,114.32,121.3),1.05,brass)
rod((-97,114.32,121.3),(-97,114,121.3),.45,black)
group('09 Carriage clock')
scene.frame_set(int(rows[-1][0]))
scene.timeline_markers.new('Bare linen',frame=1)
scene.timeline_markers.new('Final oil surface',frame=int(rows[-1][0]))
scene['Timeline']=f'1–{finish_frame} • 24 fps • each exposure uses its recorded pigment state'
scene.timeline_markers.new('Move into the paint',frame=int((data/'closing.txt').read_text().split()[0])+1)
scene.timeline_markers.new('Final framing',frame=finish_frame-21)
