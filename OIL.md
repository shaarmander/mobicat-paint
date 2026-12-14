# Mobicat Paint · Oil studies 3C–3E

The advanced oil solver is an opt-in CPU prototype in the canvas executable.
A score without `oil_solver` still takes the [3B path](CANVAS.md).
The standard studio, artist API and browser viewer keep their existing
defaults. The 3D movies are rendered from simulated geometry.

## Run a study

Use C++17, OpenMP, Make, Python 3 with NumPy and FFmpeg.

```sh
make -j2 canvas
make test-oil
python3 oil-study.py convergence.csv --jobs 3
python3 canvas.py Bridge.paint bridge.scene --support tight --density 8
python3 test-canvas.py bridge.scene
```

For the complete captioned, scored film, install Pillow and DejaVu Sans
or DM Sans and DM Mono. Use an output directory that does not yet exist.
Allow several minutes and at least 2 GB free.

```sh
python3 oil_demo/reproduce.py oil-output
```

The script captures the nine recorded takes, checks strand clearance, writes
camera paths, renders each native view and exports two H.264/AAC movies.
It also writes `convergence.csv`, `state.csv` and the raw spatial scenes.
Playback changes do not advance the simulation.

| Score | Experiment |
| --- | --- |
| [Oil-Test.paint](Oil-Test.paint) | Small nylon bright over a preloaded strip. Repeat at four grids and three rates. |
| [Flex.paint](Flex.paint) | A 38-strand round sable presses, turns and reverses. Change the dip amount to 0, 0.015 or 1.5. |
| [Impasto.paint](Impasto.paint) | A loaded 42-strand filbert pulls through thick red oil. |
| [Bridge.paint](Bridge.paint) | Seven nylon strands lift from wet paint in macro view. |

Use the [existing support and coat syntax](CANVAS.md). The opening of a score can look like this.

```text
oil_solver 2000
lift_mm 1.8
prime 0 1000 1
coat 490 493 510 507 145264 1.95 .79 0 .04
fibers 7
tool liner 6 flat nylon 0
recipe .91 .56 1
dip efc85c 1.6
```

* Specify `oil_solver` before creating tools and coating the ground.
  Choose 1000, 2000 or 4000 Hz for link dynamics, contact, active oil
  flow and bridges. Handle keys, the support, aging clock and capture
  scheduling run at 1 kHz. The solver interpolates the moving clamp over
  substeps. Free leveling runs every 40 ms.
* `lift_mm` adds up to 30 mm of clearance as pressure eases below 0.14.
* `recipe` sets body, pigment volume fraction and initial structure for
  subsequent dips. Values lie in [0, 1]. A dip is finite. Blending, pickup,
  wicking, stirring and redeposition mix state by volume.

## 3C · Units and convergence

The nominal canvas measures 250 mm square. One board unit is 0.25 mm.
A layer with thickness 1 is 35 µm. One inventory unit is 0.0021875 µL.
The force scale is 1 mN. Pressure gradients drive a depth-integrated
flow with stresses in Pa. The model estimates mass in mg using a mixture
density based on the pigment fraction. These scales and material presets
are assumptions awaiting physical calibration.

Underpaint starts at four samples per board unit in sparse blocks.
The first contact or yielding flux splits each affected block conservatively
to the requested density. Refined blocks persist. Contact quadrature increases
at coarser spacings. The yarn and film contact mesh remains 4,000 square,
and the membrane remains 101 square. The higher density resolves pigment
and flow inside each mechanical cell.

The 280 ms benchmark holds the tool, gesture, material and starting coat
fixed. The four principal measurements are cumulative volume laid down
and picked up, integrated normal force and integrated tangential-force
magnitudes. Both volume counters include liquid bridge exchanges.

| Quantity | Reference at 7.8125 µm and 4 kHz | Change from 15.625 µm | Change from 2 kHz |
| --- | ---: | ---: | ---: |
| Deposit | 0.138755 µL | 0.042% | 0.574% |
| Pickup | 0.022412 µL | 0.062% | 0.962% |
| Normal impulse | 0.621005 mN·s | 0.038% | 0.251% |
| Drag impulse | 0.156143 mN·s | 0.138% | 0.352% |

`make test-convergence` runs all 12 combinations. Each comparison changes
one setting and divides the absolute change by the finest reference value.
The test requires under 2% for all eight comparisons and relative volume
imbalance below 1e-5. This is a refinement check for a single stroke.
The detailed ridges, collision counts, bridge events and every brush shape
have no such convergence guarantee. No experimental force data was used.

## 3D · Bristle mechanics

Each tapered representative strand has 24 inextensible links. A local
material frame transports two elastic bending coordinates and one twist
coordinate per free hinge. Angular inertia and damping give recovery after
release. The first tangent follows the clamp. A unilateral angular projection
handles normal loading and can buckle an axially compressed strand.
A final triangle clearance pass enforces the vertical radius envelope.

Swept bounding boxes screen pairs of links. Closest-point tests, conservative
advancement along linear sweeps, tangential friction and wet attraction
give equal and opposite contact forces. Multiple loaded links on each strand
can transfer oil. Tests include a crossing missed by both endpoint snapshots.
The pair solver is compliant and iteration-limited. Some strand overlap is
possible, particularly near dense clamps. The clearance audit checks the
canvas at eight subdivisions per link on saved frames, with tolerance 1e-4
board units. It does not certify zero interstrand overlap.

## 3E · Wet oil and breakup

The mobile oil tracks structural breakdown and recovery, body, pigment
fraction and cure. Its yielded branch uses a square-root Herschel–Bulkley
term with a high-shear viscosity floor. The solver integrates the vertical
shear profile with two or six samples. Surface slope, capillary pressure,
brush traction and squeeze pressure move mobile pigment through cell faces.
A bounded leveling exchange prevents neighboring columns from overshooting.
The cured layer stays fixed.

The controlled material test in `test-oil.cpp` applies a shear rate of
600 s⁻¹ for 0.7 s followed by four seconds of rest. Its model yield stress
goes from 162.1 to 62.1 to 156.2 Pa. The graph in the film is this separate
material test. Reproduce it with `make test-oil PROBE=state.csv` using a new file.

At separation, a local liquid bridge draws finite volume from the brush and
film. Eight connected volume elements follow a 3D centerline under tension,
viscous drag and gravity. Stretch and surface tension thin the neck. A
break leaves two retracting ends. The solver returns their inventory to
the film and bristle. The macro camera ray-tests those elements. These
slender bridges and the depth-integrated film approximate free surfaces.
The solver does not resolve arbitrary 3D overturning or spray. Droplets
can appear overly round and ridges can show repeated bumps. Two mobile
colors in one cell mix immediately. Spectral optics and long-term curing
remain separate milestones.

## Recorded data

MPC5 extends [MPC4](CANVAS.md). Use trusted local scenes with
`canvas.frames(path, telemetry=True, filaments=True)`. Each result contains
pose, strand array, membrane displacement, contact height, statistics and
the liquid geometry. Statistics 0–7 follow MPC4. Entries 8–19 give the
height bound, bridges formed and torn, pair, swept and wet interactions,
peak hinge twist and bend in radians, minimum recorded structure,
multi-link events, normal impulse and drag impulse. Counts are accumulated
solver events. Repeated contact can contribute multiple times. Each filament
row stores two XYZ endpoints, RGB and a radius in board units.
