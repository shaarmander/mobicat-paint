def project(pts):
    data=[]
    for pt in pts:
        q=world_to_camera_view(scene,cam,Vector(pt))
        data.append([1080*q.x,1920*(1-q.y)])
    return data
def shoot(name):
    location,aim,lens={'hero':((20,-246,154),(0,0,121),62),
                       'detail':((-59,-218,165),(-3,0,116),73),
                       'room':((84,-313,147),(7,10,133),51)}[name]
    cam.location=location;cam.rotation_euler=(Vector(aim)-Vector(location)).to_track_quat('-Z','Y').to_euler()
    cam.data.lens=lens
    cam.data.dof.use_dof=True
    cam.data.dof.focus_distance=(Vector((0,0,125))-Vector(location)).length
    cam.data.dof.aperture_fstop=.031
    cam.data.dof.aperture_blades=9
    suffix=''
    scene.render.filepath=str(root/(name+suffix+'.png'))
    bpy.context.view_layer.update()
    face=project([panel.matrix_world@Vector((x,-1.58,z)) for x,z in [(-51,51.225),(51,51.225),(51,-51.225),(-51,-51.225)]])
    tray=project([(x,y,57.6) for x,y in [(-42,-19),(42,-19),(42,-43),(-42,-43)]])
    cat=project([(x,214,z) for x,z in [(-51.9,302.5),(17.1,302.5),(17.1,233.5),(-51.9,233.5)]])
    clock=project([(x,115.4,z) for x,z in [(-107.5,131.8),(-86.5,131.8),(-86.5,110.8),(-107.5,110.8)]])
    info=dict(face=face,tray=tray,cat=cat,eye=location,clock=clock)
    print('CORNERS',info)
    if not os.getenv('PAINT_DIR'):(root/(name+'.json')).write_text(json.dumps(info))
    if os.getenv('PAINT_DIR'):
        cam.name='Camera • '+name
        scene.render.filepath=str(data/(name+'.png'))
    if os.getenv("PACK") and name=="hero":
        scene.render.filepath="//frames/Mobicat-"
        scene.render.resolution_percentage=100
        scene.cycles.samples=52
        for screen in bpy.data.screens:
            for space in screen.areas:
                if space.type=="VIEW_3D":
                    space.spaces.active.region_3d.view_perspective="CAMERA"
                    space.spaces.active.overlay.show_overlays=False
                    space.spaces.active.shading.color_type="TEXTURE"
        # Match the film's subpixel framing by changing the lens and
        # sensor shifts, leaving the other cameras and geometry untouched.
        for row in (data/'closing.txt').read_text().splitlines():
            index,x,y,zoom=map(float,row.split())
            f=round(index)+1
            cam.data.lens=lens*zoom
            cam.data.shift_x=(x-540)*zoom/1080
            cam.data.shift_y=(960-y)*zoom/1080
            cam.data.dof.aperture_fstop=.031*zoom*zoom
            for prop in ['lens','shift_x','shift_y','dof.aperture_fstop']:
                cam.data.keyframe_insert(data_path=prop,frame=f)
        scene.frame_set(1346)
        bpy.ops.file.pack_all()
        scene['Design']='Palm Salon | Mobicat Paint'
        scene['Set']='Hide collections 11 and 12 to see the bar without the studio easel.'
        bpy.ops.wm.save_as_mainfile(filepath=str(root/'Amberlight.blend'),compress=True)
    if not os.getenv('SKIP'):bpy.ops.render.render(write_still=True)
if os.getenv('PAINT_DIR'):
    master=cam
    for name in ['detail','room','hero']:
        if name=='hero':cam=master
        else:
            cam=master.copy();cam.data=master.data.copy();scene.collection.objects.link(cam)
        scene.camera=cam
        if name=='room':
            scene.render.resolution_x,scene.render.resolution_y=1200,1500
        else:scene.render.resolution_x,scene.render.resolution_y=1080,1920
        if name in os.getenv("VIEWS","hero,detail,room").split(","):shoot(name)
        else:
            os.environ['SKIP']='1'
            shoot(name)
            del os.environ['SKIP']
else:
    for name in os.getenv("VIEWS","hero,detail").split(","):shoot(name)
