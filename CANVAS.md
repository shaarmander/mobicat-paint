# Stretched canvas study

Build the optional 3B CPU renderer with C++17, OpenMP, Python 3, NumPy
and FFmpeg. Existing studio sessions and MPC2 replays keep their 3A behavior.
The new solver is available through the CLI and Python capture API.

```sh
make canvas
make test-canvas
OMP_NUM_THREADS=4 python3 canvas-study.py comparison
```

The study exports three silent section views with identical ferrule positions,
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
MPC3 is a temporary, trusted, little-endian interchange format.

## Model and limits

* **Brush.** Each representative strand has 24 inextensible links. An
  integrated cantilever bending mode distributes curvature using lever arm
  and tapered flexural stiffness. Only the first tangent is fixed. Damped
  angular recovery, drag, repulsion and wet attraction at three cross sections
  influence the pose. A search for the loaded angle precedes local triangle
  clearance checks. This reduced model does not resolve torsion, all pairs of
  swept volumes or every independent vibration mode.
* **Paint.** A swept parabolic footprint deposits finite oil volume and can
  pick up wet pigment. Tiles contain 32 by 32 texels and allocate on demand.
  Density 4, 8, 16 or 32 selects samples per board unit. Density 32 gives
  1,120 samples across a 35-unit close-up. This is a sparse fixed density per
  take. Large filled paintings at high density can consume many GB. The
  1,000-square contact grid uses averaged thickness. Both camera and solver
  add the same interpolated cloth height. The fine optical layer resolves
  pigment tracks and thread highlights. The fine grid has no independent
  fluid transport solver, and individual yarns do not collide with fibers.
* **Support.** A 101 by 101 mesh uses tension in two directions, a discrete
  bending term, velocity damping and four pinned boundaries. Contact loads
  are estimated from angular deflection, stiffness and reach. Their reaction
  drives the next millisecond of fabric motion. The displaced surface changes
  the next bristle solve. The parameters are relative studio controls,
  without calibration to force, length or tension in SI units.
* **Tests.** The regression compares rigid, tight, loose, reduced pressure,
  near-edge and higher-density runs. It verifies recovery after 4.5 seconds,
  pinned edges, link lengths, clearance on replay frames, pressure response
  and equal handle motion. The engine also audits pigment mass on exit.
