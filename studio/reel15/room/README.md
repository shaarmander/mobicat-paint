# Walnut studio

This is the default room for the bundled overhead film. A Cycles render supplies the desk, spare brushes, palette, paint, cup, knife and canvas edge. The oil simulation supplies every painted pixel. The arm, loaded brush and their shadows are rendered for each frame. The full-size painting export does not use the room or its lighting.

## Use it on the next painting

Keep this room directory with the engine. Use the supplied session as the starting point, with the new marks, poses and camera cuts. Run the regular rebuild from the archive root. The included 1080 × 1920 background is already rendered. No Blender installation is needed to record a new film.

The session calls prepare.py before the main film pass. For a custom render directory, run the following command from the engine directory before the film program.

```sh
python -m studio.reel15.room.prepare /path/to/render-directory
```

The camera looks straight down at a 25 cm square support. The framing spans 27.70 cm horizontally at the painting plane. Keep the original projection for camera zero. The supplied session reprojects the surrounding desk into the other overhead crops. Angle changes and other rooms require a matching background. The camera does not orbit the rendered props. The macro inserts use their own contact optics. Set MOBICAT_ROOM=legacy during the build to use the original camera backgrounds.

## Change the set

Run `bash bake.sh` to generate Walnut.blend. It is an editable Blender 4.3 Cycles scene with the grain textures packed. Render a replacement atelier.png at 100% scale, using the same camera. The background includes a blank canvas for contact shadows. During playback the canvas interior is replaced with the simulated surface. The following commands regenerate the original set from the procedural source in this directory. They replace the baked image, so save any edited version elsewhere first.

```sh
bash bake.sh
SAVE_BLEND=1 LAYOUT_ONLY=1 blender -b --factory-startup --python-exit-code 1 --python atelier.py
```

timber.py creates the color and grain relief fields with NumPy, SciPy and Pillow. atelier.py builds the room in centimeters. A rectangular light at (−20, 16, 36) cm provides the main illumination. The CPU film renderer uses quarter millimeters and a corresponding emitter center of (−800, 640, 1440). Update both when changing the key position. Its moving shadows use projected triangles and three interpolated blur widths. They approximate soft occlusion on the painting plane. The moving robot does not appear in reflections on the fixed props.
