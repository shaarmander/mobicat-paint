# Mobicat Paint

## Start a painting

[Physical oil and artist sketchbook](PHYSICAL.md) · Every easel painting uses the same per-hair oil solver. Both wet and layered studies get wet pickup, nine-band mixing and local 3D brush release. Run `make test-physical` for a metered pour and a replay check across thread counts. Use the sketchbook to revise strokes and inspect the simulated canvas beside a reference.

[Wet-on-wet oil workflow](PAINTING.md) · The default for new easel paintings. Use an adaptive stroke budget, blend colors on the canvas and finish with selective detail. Choose `--style layered` for the earlier style. [Project guide for future sessions](AGENTS.md)

```sh
python -m pip install numpy scipy Pillow
bash rebuild.sh plan --input examples/tide.json
bash rebuild.sh --input examples/tide.json
```

Run `bash rebuild.sh` without arguments to paint the Amberlight portrait and both vertical edits. See [planner details](PLANNER.md) and [material controls](session/BLENDING.md).

## Studio and historical examples

[Palm Salon easel](studio/easel/README.md) · Bar studio, photo time-lapse and brush-only inserts.

[Walnut studio](studio/reel15/room/README.md) · Overhead room, lighting and brush shadows for new reels.

[Planning an oil study](ROUTING.md) · Order authored passages, preserve overlaps and choose brushes within a stroke budget.

[Milestone 14 · Oil in motion](MILESTONE14.md) · Page a full canvas, inspect bending hairs and a blade, and reproduce the After Rain comparison.

[Milestone 13 · Wet oil contact](MILESTONE13.md) · Run the per-hair solver, reproduce the flow controls, and render a macro film.

[Milestones 9–12 · Three oil studies](STUDIO12.md) · Reproduce Nocturne, Citrus and After Rain. Run the force-driven brush, inspect wet paint, replay the robot and test the RTX 5080 kernels.

[Milestones 5.2–8 · Sunbeam](STUDIO8.md) · Paint two oil studies, replay the hand and tools in a browser, and measure dense brush contact. Includes CPU builds and experimental RTX 5080 kernels.

[Milestone 5.1 · How a brush shares a load](COUPLING.md) · Push one hair, see how far the seventh moves, and measure contact in four paired oil strokes.

[Milestone 5 · Inside an oil brush](MILESTONE5.md) · Run the packed oil brushes, compare measured strokes, render *Poppies* and test the experimental RTX 5080 contact backend.

[Milestone 4 · An oil painter with feedback](MILESTONE4.md) · Try strokes on copies of the wet canvas, compare the results, and carry a lesson from a seascape into a cat portrait. Includes reproducible 3D films.

[4A and 4B · Learning the brush](PRACTICE.md) · Use the calibrated oil brushes, run the 16 paired tests and film the new sleeping cat sketch.

[3E.1 · Local 3D oil](FREE-SURFACE.md) · Reproduce the brush-lift comparison, inspect individual fluid particles and check the volume of the reconstructed mesh.

[3C–3E · Advanced oil study](OIL.md) · Run the grid and time-step benchmark, compare matched brush loads and watch liquid bridges form during lift. This historical CPU benchmark has its own 3D replay.

[3B · Brush, oil and stretched linen](CANVAS.md) · Follow a single 3D stroke across five surfaces, inspect its forces, or compare three support tensions.

[3D replay](SPATIAL.md) · Orbit the canvas in a browser or render a film with close-ups of brush contact.

[Artist API](ARTIST.md) · Paint with Python or a local MCP client, save a session and replay with a visible brush.

[Physical toolkit](TOOLKIT.md) · Build a brush, print with foam, lift paint with cloth or replay the eight-tool cat.

[Brush memory and arm control](MEMORY.md) · Reuse a brush, compare grips and render the cat.

[Timed gestures and speed test](TIMING.md) · Try the 1 kHz brush solver, record pointer timing or replay the 637-stroke study.

**A physically simulated digital painting engine.**

The Mobicat Paint Engine runs on the CPU with an eight-segment fiber brush, four paint formulations and a local studio. The folder includes two authored scores for the sleeping cat and an explicit 3D handle motion. No photo, guide image or target-matching pass enters the renderer.

Run `make gallery` to render the sleeping cat and a matching brush test in all four paints. The portrait uses 637 strokes in oil, acrylic and gouache, and a separate 141-stroke watercolor study.

## Quick start on Linux

The renderer needs a C++17 compiler and Make. The local studio also needs Python 3.9+ and a browser. The following commands target Ubuntu or Debian.

```sh
sudo apt install git build-essential python3
git clone https://github.com/shaarmander/mobicat-paint.git
cd mobicat-paint
make studio
```

For a first render without a browser, run these commands from the repository root.

```sh
make
./mobicat-paint 512 stroke.ppm still oil < Motion.paint
```

The output is a PPM image you can open in an image viewer. Install optional tools for PNGs, time lapses and the 3D brush demo with `sudo apt install imagemagick ffmpeg libcairo2 fonts-dejavu-core`. Run `make demo` to make `Contact.mp4`. The optional studio smoke test uses Node.js 18 or newer.


## Painting in the studio

Open http://127.0.0.1:8219/ on the same computer if it does not open automatically. Stop with Ctrl+C. The server binds to loopback for one local user. Browser state is transient. Save your painting before reloading the page.

1. Select a paint. Changing the formulation replays the whole board. One board uses one paint at a time.
2. Choose Blank canvas. Draw a blue line with the flat brush. Select a warm yellow and pull it across the blue. By default, each stroke loads a fresh brush. Enable Keep paint between strokes for a reusable brush. The drag preview is a line. Releasing the pointer runs the native solver.
3. Choose Dry the paint. Select Clean blender, pull from the middle of the blue onto untouched paper and inspect what leaves the brush. Repeat for acrylic, then gouache with Brush water at 1. Drying advances by simulation time rather than wall-clock seconds.
4. Choose Sleeping cat. The watercolor version uses 141 marks and the other paints use 637. Use Save PNG for the 900 px studio image or Save strokes to render at higher resolution. Undo and formulation changes can take several seconds because they replay earlier marks.

The interface is a local workstation app. It requires the native executable and local server. Opening desk.html alone will not run it. Pointer input supplies the projected path and pen pressure where available. Use explicit handle keys for full 3D motion.

## Render from the terminal

    make
    make test
    make still PAINT=gouache SIZE=1220
    make movie PAINT=oil SIZE=1440
    make movie PAINT=watercolor SIZE=1220
    make demo
    make gallery
    ./mobicat-paint 1440 study.ppm < Study.paint

The renderer writes binary PPM. The still and gallery commands need ImageMagick 6 with convert, montage and DejaVu fonts. Movies require FFmpeg with libx264 and an even square size. The close-up uses the Linux Cairo runtime libcairo.so.2 and DejaVu Sans. The executable accepts sizes from 128 to 4096. Numerical sampling and the automatic fiber count vary with resolution. Move previous outputs out of the source folder before rebuilding if you want to keep them.

Make gallery renders four portraits and a comparison with the same 3D keys, initial pigment colors, load and rest intervals in each formulation. The comparison uses the default support color for each paint. Run bash test-ui.sh with Node 18+ after make to test the local server, undo, redo, paint selection and drawing using simulated input. The script uses a mock DOM. Browser layout, hardware stylus input and browser downloads have not been verified.

## Brush scores

Write one command per line. Lines beginning with # are comments. Coordinates use a 1000-unit board with the origin at top left, X right, Y down and positive Z away from the canvas.

    paint oil
    brush 1.5 .35 .85 12 .3 .18 1
    medium .64 .12 .58 .78
    c76031 95 100 500 2 350 420 88 780 520 4
    rest 25
    mix ffc45d 9b3625 .25 100 270 500 20 600 470 55 800 520 2

- paint selects oil, acrylic, gouache or watercolor before the first mark. It can also be supplied as the final command-line argument after still, video, record or trace.
- brush sets load, pickup, flex, roll in degrees, tilt, lateral displacement and pressure. Zero load starts with no paint. The UI gives the intended ranges. The first four numerical material controls under Paint and bristle behavior set the medium command.
- medium sets mobility, yield threshold, wet cohesion and lift softness in the interval 0 to 1. These interact with the formulation.
- water sets brush wetting from 0 to 2 for gouache and watercolor. It controls dry pigment recovery and local capillary transport.
- A hex pigment and strength from 0 to 100 precede at least two x, y, width triples. Width guides the downward motion through an assumed crowned brush profile. The actual footprint depends on which nodes hit the paint surface. A mix command supplies two hex colors and a fraction of the second in place of one color.
- fibers selects a count from 1 through 4096. Use 0 for automatic density. Dense explicit runs cost more. The engine normalizes fresh load and deposition by density.
- rest advances the curing clock. Values are relative, not real seconds. !1.2 changes the replay pacing. @8 holds eight frames.

## Driving the ferrule

See Motion.paint for the crossing in the video. The last stroke is a series of handle poses. The syntax is handle, hex color, strength, diameter and at least two groups of six numbers. Each group gives X Y Z yaw tilt roll. Positions use board units and angles use degrees. The position is the center of the clamped ends. Yaw sets the direction of travel used by the tilted shaft. Tilt is measured from vertical. Roll rotates the footprint on the canvas plane. These are projected ferrule controls, not a rigid-body six-axis robot calibration. Each key interval uses 40 integration steps with Catmull-Rom interpolation. Use enough keys to keep movement slow. Keep Z high enough that the clamp never reaches the surface. Free length is approximately 75% of diameter plus 3.5 raster pixels.

    ./mobicat-paint 640 demo.ppm trace < Motion.paint > fibers.txt

Each trace frame starts with stroke number, step, total intervals, fiber count, contact count and XYZ handle coordinates. Each following row contains the nine XYZ node positions of one fiber, in raster units. The record option instead writes a binary stream used by camera.cpp. The camera displays every other solver step of explicit handle strokes at 24 fps, with the pigment at each tip, the evolving canvas and the number of fibers with a positive contact correction. The metal ferrule, dry hair color, cast shadows and camera tracking are display geometry. The strokes and fiber positions are computed by the solver.

## Original four-medium renderer

The following sections describe the standalone `mobicat-paint` executable. The current easel uses [nine-band wet transfer](session/BLENDING.md) with [physical oil](PHYSICAL.md).

### Mechanical model

The root and first link of each fiber are clamped. Each numerical step predicts the other seven nodes, then uses four XPBD sweeps for length and second-difference bending. Compliance includes the fixed step factor. Canvas height includes tooth and accumulated film. Contact uses local vertical projection, a stick threshold and bounded sliding friction. A final fixed-length projection checks tapered segments at every triangle boundary on the textured paint surface. The 3D film camera reads the same heights. See [surface contact](SPATIAL.md#surface-contact-3a) for assumptions and tests. Contact load is a proxy from vertical corrections. No mark is deposited by an airborne brush.

A 3D spatial hash is rebuilt every fourth step. Tips can attract a nearby wet neighbor, retain it over a short separation and repel it at very short range. This is sparse nearest-neighbor coupling, not full strand self-collision. Each node holds a finite local paint inventory. Capillary feed replenishes the distal nodes from their neighbors. Contact substeps can lift, mix and redistribute mobile pigment.

### Material model

| Formulation | Behavior |
|---|---|
| Oil | Slow setting, high drag, relief and wet highlights |
| Acrylic | Faster irreversible film formation and lower relief |
| Gouache | Opaque matte skin with a finite soluble fraction |
| Watercolor | Transmitted color, paper grain, local wetting, absorption, staining and limited lifting |

The engine mixes three broad optical bands using a K/S approximation. Wash layers use an exponential transmission model. Flow above yield, shear-driven exchange and capillary redistribution are local empirical updates. Mobile film binds over time. Gouache and watercolor have a soluble reservoir above a permanent stain. Water is a saturation field. The volume audit accounts for paint, not water or solvent. These are artist-oriented approximations without measured pigment spectra, physical units, full fluid dynamics or real curing chemistry. Light paint in a watercolor score does not erase a dark wash. Paper.paint leaves the highlights open instead.

## Checks

The native suite checks repeatability, no-load behavior, wet versus dry transfer, individual medium controls, parser errors, lift-off, absence of transfer in air, dry pigment recovery and a short 2048-fiber run. The reported peak relative stretch is the largest final segment-length deviation divided by rest length. It is a numerical constraint metric, not a measured material strain. The volume audit fails above 0.01% relative error. The source and tests were exercised on Linux.

## Source guide

- [mobicat-paint.cpp](mobicat-paint.cpp) reads strokes, maintains the canvas and renders frames.
- [fibers.h](fibers.h), [solve.h](solve.h), [surface.h](surface.h) and [contact.h](contact.h) handle bristle motion, contact and paint transfer.
- [materials.h](materials.h) defines the four paints and their drying and mixing behavior.
- [Motion.paint](Motion.paint) drives the brush demo. [Swatches.paint](Swatches.paint) is a small starting point for custom scenes.

Only run trusted stroke files. The studio is for a single local user. Keep it on the loopback interface.

## Credits and license

Developed with ChatGPT and Codex assistance. The C++ simulator renders the examples from stroke instructions. The project is available under the [MIT License](LICENSE).
