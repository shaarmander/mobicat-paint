# Timed gestures

A gesture supplies a path, a normalized push into the canvas, and independent yaw, tilt and roll angles over time. The solver evaluates one step per simulated millisecond. This is an offline step rate. Rendering a second of brush movement can take several seconds on the CPU.

## Reproduce the speed test

Run these commands from the root of this branch with a C++17 compiler and Make.

```sh
make
./mobicat-paint 1000 slow.ppm meter < Sweep.paint > slow.csv
sed 's/160 1200$/160 300/' Sweep.paint | ./mobicat-paint 1000 fast.ppm meter > fast.csv
tail -1 fast.csv
tail -1 slow.csv
./mobicat-paint 1000 articulation.ppm meter < Articulation.paint > pose.csv
```

[Sweep.paint](Sweep.paint) lays down a gold stripe, then crosses it with the same 320-fiber blue brush in both runs. Only the blue stroke duration changes. On the reference Linux build, the 300 ms sweep left 64,865 net volume units and the 1200 ms sweep left 152,187, about 2.35 times as much. This is specific to that simulated canvas, formulation, resolution and path. Volume units are internal. The ratio does not imply a general law for real oil paint.

The meter CSV has one row per timed sample including the starting pose at 0 ms. Position and pressure refer to the requested controls. The contact column counts bristles with a loaded contact node. Net paint is cumulative transfer from brush to board minus pickup since the start of this stroke. Speed is the 3D handle displacement per second in 1000-unit board coordinates. The first sample initializes the fibers. It deposits no paint.

[Articulation.paint](Articulation.paint) compares a pressure sweep across the top with a brush rolling onto its edge below. Both use the same horizontal motion profile. Pigments differ for legibility.

## Write a stroke

```text
gesture arc 155370 100 110 800
at   0 100 540 0    -10 20   0
at  30 290 440 .8   -20 24   8
at  65 600 420 .95   12 30  50
at 100 890 530 0     21 23  84
end
wait_ms 120
```

- A header contains a label (letters, digits, hyphens or underscores), hex pigment, strength from 0 to 100, brush diameter from 1 to 500 board units and integer duration from 2 to 30,000 ms.
- Each key contains percent time, X, Y, normalized pressure, yaw, tilt and roll. Time starts at 0 and ends at 100. Space keys at least one simulated millisecond apart. A repeated position creates a dwell. The interpolator uses monotone cubic Hermite curves per channel, with zero derivative at interior reversals. Use unwrapped angles to rotate across 180 degrees.
- XY locates the nominal tip before bending. Pressure from 0 to 1 commands brush penetration. Actual contact depends on the fiber geometry and surface. Yaw rotates in the board plane from positive X toward positive Y (±720 degrees). Tilt inclines the shaft away from vertical (±65 degrees). Roll turns the brush across its width (±360 degrees).
- The current brush supplies load, pickup, flex and displacement. Timed keys override the three static orientation and pressure controls. Each gesture starts with a fresh brush unless you select a [named brush](MEMORY.md).
- `wait_ms` advances the simulation clock by 0 to 30,000 integer milliseconds. Wet film is aged lazily when revisited. Settling still runs after a stroke. No full-board flow runs during waits.
- `!2` stretches the 24 fps replay to twice the frame count for the motion. It leaves the solver unchanged. Initial and final video holds are separate. Older width paths and explicit handle commands retain their original distance and step conventions.

## Paint the cat

```sh
python3 timed-cat.py > /tmp/TimedCat.paint
./mobicat-paint 768 timed-cat.ppm meter < /tmp/TimedCat.paint > /tmp/cat.csv
```

The converter reuses all 637 authored curves in Drowsy.paint. It estimates the heading from adjacent points, varies pressure with intended width and applies duration and angular profiles for blocking, feathering, scumbling, lining, pulling and flicking whiskers. Adjust the profiles in [timed-cat.py](timed-cat.py). No image input or automatic visual planning is involved.

## Studio

Capture stroke timing is enabled by default on the drawing surface. The studio records pointer event timing, uses pen pressure when present and estimates yaw from consecutive positions. Tilt and roll come from sliders. Recording is limited to the first 30 seconds and up to 1,800 path samples per stroke. The preview is approximate. The solver runs after release. Uncheck timing to author legacy width paths. The Sleeping cat button loads the original study.

## Model and checks

The timed contact weight combines swept travel (22%) with a time-based wicking term (78%, nominal 640 board units per second). Both are modulated by contact load and finite paint availability. These are empirical controls. Bristles and capillary replenishment now step at a fixed time interval on this path. One second maps to one internal drying time unit. The coefficients are uncalibrated, and fast rotations and long jumps can undersample a path.

Run `make test` for native and timing checks (Python 3) and `bash test-ui.sh` for the local server and mock pointer checks (Node 18+).
