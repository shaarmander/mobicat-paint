"""Render the bar without the foreground easel from the packed project."""
import bpy,os
from mathutils import Vector
s=bpy.context.scene
for c in ['11 Easel and materials','12 Animated paint and palette']:
    bpy.data.collections[c].hide_render=True
camera=s.camera
camera.location=(32,-360,135)
camera.rotation_euler=(Vector((-13,160,151))-camera.location).to_track_quat('-Z','Y').to_euler()
camera.data.dof.use_dof=False
camera.data.lens=43
s.render.resolution_x,s.render.resolution_y=1296,900
s.cycles.samples=int(os.getenv('SAMPLES',48))
s.render.filepath='//Palm-Salon-Bar.png'
bpy.ops.render.render(write_still=True)
