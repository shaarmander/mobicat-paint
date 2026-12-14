# 3B · Brush, oil and stretched linen

Build the optional 3B CPU renderer with C++17, OpenMP, Python 3, NumPy
and FFmpeg. Existing studio sessions and MPC2 replays keep their 3A behavior.
The new solver is available through the CLI and Python capture API.

```sh
make canvas
make test-canvas test-material
OMP_NUM_THREADS=4 python3 material-study.py five --width 960
```

The five-surface study replays one 1.9-second movement of a 26-unit round
sable at 8× slow motion. The camera moves in, follows the brush, and inspects
the settled oil. The output directory includes the uncaptioned silent video,
an MPC4 scene, the camera file and a per-frame forces CSV. Use
`--capture-only` to skip video encoding. Use an empty output folder.

The input in [Materials.paint](Materials.paint) gives one brush the same
depth command across the central part of each strip. The backing, tool,
azimuth and tilt stay fixed. The moving brush picks up pigment as it goes.
The measurements characterize this pass with its brush history. Use
`make test-material` for isolated controls with fresh contact state.

| Surface | Mean tangential load / normal load |
| --- | ---: |
| Bare linen | 0.300 |
| Primed linen | 0.242 |
| Thin wet oil | 0.201 |
| Wet impasto | 0.299 |
| Cured oil | 0.258 |

Each value is the time average of the ratio of summed tangential force
magnitudes to summed normal force. Include the central 30 units of each
50-unit strip while the commanded pressure exceeds 0.729. MP4 camera holds
do not count as extra samples. This is a dimensionless simulation result.
The parameters have no calibration to a particular physical brush or oil.

### Preparing the support

Set the support and density through `canvas.capture`. Put any primer before
the first coat and all coats before the first timed action or tempo command.

```text
prime 425 1000 1
coat 475 471 525 529 138c91 .62 .04 0 .08
```

* `prime left right fill` fills valleys along a full-height strip.
* `coat left top right bottom hex thickness body cure ridge` loads a
  rectangular initial condition. Bounds are integer, right and bottom
  exclusive. Thickness is positive up to 30. Fill, body, cure and ridge
  range from 0 to 1. Body increases yield and consistency. Cure sets the
  immobilized fraction and the age of the remaining binder. At 1, the
  entire coat is fixed. Ridge controls the amplitude of the initial relief.

### Comparing supports

`OMP_NUM_THREADS=4 python3 canvas-study.py comparison` exports three silent section views with identical ferrule positions,
orientation, clock and lens. The CSVs contain loaded fiber counts and maximum
vertical displacement across the support. Coordinates span 1,000 board units.
The cutaway clips the foreground at Y = 508. Its exposed hem is illustrative.
The mechanical boundary remains at the edges of the full board.

## Custom painting

```sh
cat Canvas.paint Inlay.paint > study.paint
python3 canvas.py study.paint sweep.scene --support tight --density 32
python3 test-canvas.py sweep.scene
```

Give the renderer a text file with one lens key per output frame. Columns are
scene frame (nondecreasing), target XYZ, azimuth, inclination from overhead
and field width. Repeat a frame to orbit a frozen pose.

```sh
python3 - <<'PY' > lens.txt
from canvas import frames
for i,(pose,hairs,z,relief) in enumerate(frames('sweep.scene')):
    if pose[0]==2 and pose[1]==1:
        x,y=hairs[:,72:74].mean(axis=0)
        print(i,x+2,y,3,-15,55,35)
PY
OMP_NUM_THREADS=4 python3 canvas.py sweep.scene detail.mp4 --track lens.txt
```

Python callers can pass a validated artist project to
`canvas.from_project(project, path, support='loose', density=16)`. The
project supplies the gestures and tool inventory. Its raster size is ignored.
Use a new path for every capture. This version takes timed oil gestures on
named fiber heads. Use `wait_ms` to allow free rebound. The other media,
pad tools and interactive HTML export remain available in the standard engine.
The capture and viewer use MPC4, a trusted little-endian intermediate format.
The Python iterator can still inspect MPC3. Recapture older scenes to use
the new 3D viewer.

Pass `telemetry=True` to `canvas.frames` for an extra array with normal
force, summed tangential magnitudes, load-weighted contact X, summed slide
distance in the current tick, cumulative unsigned volume transported across
cell faces, signed X volume-distance, pickup and deposition. The array is
`None` for MPC3. Flux counts each crossing, including repeated crossings by
the same paint. The 4,000-square height array excludes the 101-square cloth
displacement, which must be sampled separately and added. Coordinates on
the two meshes are (4x, 4y) and (x/10, y/10).

## Model and limits

* **Brush.** Each representative strand has 24 inextensible links. An
  integrated cantilever bending mode distributes curvature using lever arm
  and tapered flexural stiffness. Only the first tangent is fixed. Damped
  angular recovery, drag, repulsion and wet attraction at three cross sections
  influence the pose. A search for the loaded angle precedes local triangle
  clearance checks. This reduced model does not resolve torsion, all pairs of
  swept volumes or every independent vibration mode.
* **Contact.** The camera and rods share a 4,000 × 4,000 triangular
  height field of alternating yarn crowns, primer, recoverable dents and
  projected film thickness. The 1 kHz solver tests the tapered vertical
  envelope at triangle crossings. Tangential stick and slip use a spring
  capped by load, local slope, binder tack, lubrication and shear stress.
  Reaction changes strand heading, bending and optional motor drag.
  Normal load drives the membrane and yarn compression. Contact and oil
  motion are staggered, with a link clearance pass after deposition.
* **Paint.** A swept, height-weighted footprint picks up mobile pigment
  and transfers oil. A bound layer remains in place. Each 32 × 32 tile
  stores mobile and bound pigment, film depth and material state. Densities
  4, 8, 16 and 32 select samples per board unit. The highest gives 1,120
  paint samples across a 35-unit close-up. Use small studies at high
  density because a filled canvas can require many GB.
* **Flow.** Pressure gradients and opposing bristle traction drive local
  finite-volume transport every millisecond. Free-surface leveling runs
  every 40 ms. A Herschel–Bulkley law uses yield stress and a square-root
  shear term. Its inverse converts stress above yield to a rate. The
  limiter caps each face transfer at 11.5% of mobile donor volume. Both
  cells exchange the same amount of pigment. The height field averages
  thickness over each contact cell and compresses tall deposits smoothly.
  This thin-film model omits overturning, airborne paint, fully resolved
  yarns and capillary bridges. Transport and contact depend on resolution.
* **Support.** A 101 by 101 mesh uses tension in two directions, a discrete
  bending term, velocity damping and four pinned boundaries. Contact loads
  are estimated from angular deflection, stiffness and reach. Their reaction
  drives the next millisecond of fabric motion. The displaced surface changes
  the next bristle solve. The parameters are relative studio controls,
  without calibration to force, length or tension in SI units.
* **Tests.** The regression compares rigid, tight, loose, reduced pressure,
  near-edge and higher-density runs. It verifies recovery after 4.5 seconds,
  pinned edges, link lengths, clearance on replay frames, pressure response
  and equal handle motion. Material tests exercise breakaway and reversal,
  tack, compression recovery, yield, pressure-driven transport, immobile
  cured paint, pigment balance and the five-surface replay. Clearance uses
  eight subdivisions per link in recorded poses and a 0.0001-unit tolerance.
  The engine also audits paint volume on exit.
