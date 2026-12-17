# Palm Salon · The easel studio

## Make another film

Use [the oil workflow](../../PAINTING.md) for a new drawing. Run `bash rebuild.sh` for the bundled portrait. The default Studio.mp4 uses the same camera for bundled and custom studies. See features.json in the work directory for the selected passages. The clean option retains the lighting and optical drift without the brush.

The automatic path runs studio/features.py before capture and again after the material ledger is available. session/direct.py uses committed IDs to time the easel, brush poses and score. brush.cpp replays the recorded contact positions and film heights. daylight.h approximates an area light by projecting the tuft, ferrule and shaft onto the canvas. optical.h adds small shifts to the viewing rays and window fill. The room uses baked Blender plates. No per-frame Blender render is required.

To repeat the edit after camera changes, enter the matching studio work directory, set `export PYTHONPATH="$PWD/.."` and run `python direct.py && bash ../studio/easel/studio.sh`. A new choice of capture windows requires a full rebuild.

## Palette replay

The first render uses Blender when available to bake the two empty shelf crops. Keep these files locally for future renders. Without Blender or cached crops the studio retains the original static tubes and skips the moving tools. The paint simulation is identical in both cases. Each brush charge uses the recorded fresh paint volume in balance.csv. The palette estimates which of seven tube colors contribute to each mixture. It reuses existing mixtures, draws down piles, folds paint with the knife and leaves paint on the blade. Tool poses change between exposures. Brush pickup and return on the canvas stay under the control of the oil solver. Changes to the glass do not feed back into the painting.

With the optional [atelier mode](../../PAINTING.md), physical mixtures supply the solver. The glass replays actual brush dips, including zero-volume events when paint is carried over. The top and bottom comparison is available through compare_reel.py.

To use this with a previously prepared studio session, save a copy of Studio.mp4 before running these commands from the work directory. The first step refreshes both room views and palette.txt. The second renders the film again.

```bash
export PYTHONPATH="$PWD/.."
python -c 'from studio.easel.schedule import pack; pack()'
bash ../studio/easel/studio.sh
```

For a separate close view run `bash ../studio/easel/bench_study.sh` in the same work directory. Blender builds the view once. The silent Palette.mp4 shows the starting palette, each new knife mix and the finished glass. Remove bench-view.png and bench-view.json before changing the inspection camera or room.

The two shelf crops replace static tools in the original room images. After rebuilding the room or changing its cameras, regenerate the crops from the repository root with `SAMPLES=40 blender -b --python-exit-code 1 -P studio/easel/bench_plate.py`. Keep the entire tray and tool area inside the crop bounds in bench_plate.py and schedule.py.

## Earlier portrait workflow

For another edit of an already simulated session, open the matching work directory and run `bash ../studio/easel/roll.sh clean` or `bash ../studio/easel/roll.sh easel`. Both use the current marks, trace and oil.bin material stream. The easel version also needs the matching cuts, macro list and micro.mp4 from an easel or robot build.

## How it works

* The square oil study retains its 250 mm simulation scale. The room displays it enlarged on a 1.02 m wide canvas. Two fixed Cycles renders establish the lighting and depth of field. The paint is composited into that scene using four projected corners for each view.
* Each exposure advances the simulated surface by one or more whole strokes. Longer pulls receive more screen time. To review the jumps, read the .frames file. The first line gives the stroke count. Each remaining row records camera number (0 front, 1 side, 2 brush), completed strokes before the shot, duration in frames and first frame of the macro source, or -1 for a photo.
* In the included edit, eight brush contacts take 494 frames. The final 330 frames are reserved for the camera move and hold. Each macro uses bristle motion and reconstructed paint transfer between the recorded before and after patches. The easel renderer has no robot model. The clean mode never opens a brush movie.
* The 71.25-second arrangement in midnight.py uses electric piano, bass and brushed percussion. It adds contact sounds from the actual insert times. Edit schedule.py to change the cut points. Keep 1,710 frames for this score and update check.py if you change the shot selection.
* Each build checks both streams by decoding the finished movies. It also verifies frame counts, cut order and native brush contacts. Each work directory retains its own frame schedule.

## Camera during the final exposure

The 24 fps edit leaves the painting sequence unchanged through frame 1,345. The next 35 frames show the entire completed painting. From frame 1,381 the front camera follows `closing.txt`, which stores a zero-based frame index, the optical center in the original 1,080 × 1,920 view and magnification. The controls in `session/finish.json` are projected through the same canvas corners as the easel. The motion eases to rest with about a second to read the final image.

For repeat exports, keep `native.ppm` from the same simulation as `oil.bin`. The CPU renderer filters the native brush texture at multiple resolutions and combines it with the last exposure's oil lighting. The Blender packing script keys the camera lens and sensor shifts from the same path. Rebuild the scene after changing the framing.

## Lighting and animation

The Blender file contains one complete interior. The design takes its cue from the [Miaou Miaou cocktail bar](https://www.marriott.com/en-us/hotels/msptr-rand-tower-minneapolis-a-tribute-portfolio-hotel/dining/miaou-miaou/) at Minneapolis’s Rand Tower Hotel. Two arched, mirror-backed brass cabinets frame a recessed green stone bay. The pale stone counter holds a small carriage clock, citrus and shaker tins. The room also has green upholstered stools, opal pendant lamps and palms in metal planters.

The supplied Mobicat linework forms 306 emissive tube paths and two perimeter rings on standoffs. To change the design, edit cat-mask.png at 470 × 470, then run `python tubing.py` to rebuild tubes.json before regenerating the room. The script traces the central illustration. Blender constructs the two outer rings separately. The film also uses the mask to add the glow around the tubes.

All three cameras share this geometry. The clock advances 126 minutes over the painting and stops for the final hold. The mixing surface, palette knife and clock hands follow the exposure schedule.

For the quick film exports, Cycles caches the fixed parts of the same interior from two cameras. The exporter updates the oil, mixing surface and hands of the clock in the matching surface coordinates. It adds bloom around the neon. The separate close-up shots use the existing brush camera. For a different view or a fully path-traced frame, render directly from the packed Blender scene.

The surface solver exports unlit nine-band pigment converted to three reflectance channels, local slope, variance, occlusion and a thickness-based gloss proxy. See relief.inc. These are recorded after each stroke. The sharpest ridges are filtered over a 3 × 3 footprint of simulation cells. lighting.inc and oil.glsl evaluate a GGX specular response with Smith masking and Schlick Fresnel at each held exposure. A warm key, a cool fill and a pink rim approximate the studio lights in the canvas frame. Key motion and reflections are time dependent. The brush cutaways keep their own close-up lighting and reconstructed bristle motion.

The default build creates Amberlight-Light.html in the work directory. Open it locally in a WebGL 2 browser. Drag over the painting or choose Sweep light to relight the finished oil surface in real time. Close-up shows the center of the painting. The backdrop and palette remain fixed in this inspector. It embeds the maps from the last frame and shares oil.glsl with the CPU renderer.

## Render and edit the room

Run the packing command below to create Amberlight.blend, then open it in Blender 4.3.2. Use the hero camera or switch to detail. For a wider view select room as the active camera and use a 4 by 5 output, for example 1,200 by 1,500. The other two cameras use 1,080 by 1,920. Each unit is a centimeter.

The Blender Outliner contains 12 numbered collections. Hide collections 11 and 12 to inspect the room on its own. For the horizontal bar portrait, run `blender -b Amberlight.blend -P bar_view.py` from this directory. It renders Palm-Salon-Bar.png without modifying the saved cameras. The display JPEG includes additional noise reduction and highlight bloom.

The material animation uses all held easel exposures from the film. Frames corresponding to close-ups hold the previous studio state. The intermediate material uses 400-pixel pigment tiles so that the project can be shared without an external image sequence. On frame 1,346 the canvas switches to the 2,000-pixel pigment, surface normal and roughness treatment. Blender uses the Principled BSDF. Its tone mapping and reflections differ slightly from the quick film renderer.

To regenerate the fixed camera views after editing the set, change bar.py, alcove.py, foliage.py, service.py, easel.py or camera.py, then run `bash build_scene.sh` from this directory. Each PNG needs its own matching JSON camera data. Rebuild the film at the root or use roll.sh with an existing simulation.

To put a newly simulated painting into Blender, finish the film export first. In the matching work directory run `bash ../studio/easel/pack_scene.sh`. It reads the most recent exposure schedule and reconstructs the palette and canvas maps. This command writes the Blender file here. Save any hand edits separately. For a rendered wide still during packing, run `VIEWS=room bash ../studio/easel/pack_scene.sh`. The still is saved in the work directory under surfaces.

The Cormorant Garamond license is included in OFL.txt.
