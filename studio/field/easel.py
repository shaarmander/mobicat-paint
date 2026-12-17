"""Render a transparent daylight plate using the studio's real wooden easel."""
from pathlib import Path
import sys, json
dest=Path(sys.argv[sys.argv.index('--')+1]).resolve()
dest.mkdir(exist_ok=True,parents=True)
root=Path(__file__).resolve().parents[1]/'easel'
# Reuse constructors, materials, font and scale, with no room geometry.
__file__=str(root/'bar.py')
exec((root/'bar.py').read_text().split('# Room shell')[0])
exec((root/'easel.py').read_text())
area((-184,-190,305),(0,0,100),(125,120),460000,(1,.81,.56))
area((155,-133,204),(0,0,110),(180,153),220000,(.63,.8,1))
area((92,135,250),(0,0,123),(75,55),430000,(1,.89,.58))
scene.world.node_tree.nodes['Background'].inputs[1].default_value=.85
scene.render.film_transparent=True
scene.render.image_settings.color_mode='RGBA'
scene.cycles.use_denoising=False
scene.cycles.samples=20
scene.render.resolution_x,scene.render.resolution_y=1422,2528
scene.render.resolution_percentage=100
cam.location=(18,-302,145)
cam.rotation_euler=(Vector((0,0,98))-cam.location).to_track_quat('-Z','Y').to_euler()
cam.data.lens=77
bpy.context.view_layer.update()
def project(pts):
    data=[]
    for value in pts:
        v=world_to_camera_view(scene,cam,Vector(value))
        data.append([1422*v.x,2528*(1-v.y)])
    return data
face=project([panel.matrix_world@Vector((x,-1.58,z)) for x,z in [(-51,51.225),(51,51.225),(51,-51.225),(-51,-51.225)]])
tray=project([(x,y,57.6) for x,y in [(-42,-19),(42,-19),(42,-43),(-42,-43)]])
feet=project([(x,y,0) for x in [-34,34] for y in [-24,34]])
(dest/'field.json').write_text(json.dumps(dict(face=face,tray=tray,feet=feet)))
scene.render.filepath=str(dest/'field.png')
bpy.ops.render.render(write_still=True)
