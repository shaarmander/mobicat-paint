"""Bake an optional inspection view of the palette without rebuilding the room plates."""
from pathlib import Path
import sys, os
dest=Path(sys.argv[sys.argv.index('--')+1]).resolve()
root=Path(__file__).resolve().parent
__file__=str(root/'bar.py')
os.environ['VIEWS']=''
code=(root/'bar.py').read_text().split("exec((root/'camera.py')")[0]
exec(code)
scene.render.resolution_x,scene.render.resolution_y=1600,900
cam.location=(4,-83,120)
cam.rotation_euler=(Vector((0,-25,58))-cam.location).to_track_quat('-Z','Y').to_euler()
cam.data.lens=28
cam.data.dof.use_dof=True
cam.data.dof.focus_distance=(Vector((0,-28,58))-cam.location).length
cam.data.dof.aperture_fstop=.08
bpy.context.view_layer.update()
pts=[]
for x,y in [(-42,-19),(42,-19),(42,-43),(-42,-43)]:
    v=world_to_camera_view(scene,cam,Vector((x,y,57.6)))
    pts.append([1600*v.x,900*(1-v.y)])
(dest/'bench-view.json').write_text(json.dumps(dict(tray=pts,eye=list(cam.location))))
scene.render.filepath=str(dest/'bench-view.png')
bpy.ops.render.render(write_still=True)
