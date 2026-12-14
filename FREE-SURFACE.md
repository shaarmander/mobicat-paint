# Mobicat Paint 3E.1 · Local 3D oil

The reference liner has seven nylon fibers. The heavier filbert has 42 sable fibers. The two versions of each score differ by one command, `surface3d`. The before and after takes share the same handle keys, load, film, support, camera path and frame numbers. Fluid forces can change the subsequent bristle motion.

## Reproduce the 26-second comparison

Use a Linux C++17 compiler with OpenMP, GNU Make, Python 3.10+, NumPy, Pillow, FFmpeg with libx264, and DejaVu Sans or DM Sans and DM Mono. Allow several minutes for the CPU renders and about 1 GB of temporary disk space. Run from the repository root. Choose a new directory for each take.

```sh
make canvas
OMP_NUM_THREADS=4 python3 oil_demo/free_surface.py take-3e1
```

This creates the two MP4 exports and `Mobicat-3E1-Audit.csv` alongside the scenes, camera tracks and takes. The lower view at 8 seconds is a perspective projection of the recorded particle positions and bristle centerlines. Color shows height in world coordinates. The source scores request 40× slow motion. The wide section skips five of every six samples until lift. The camera also orbits paused states.

## Run just one lift

```sh
python3 canvas.py Lift-3E1.paint lift.scene --density 8
printf '211 500.14 500 0.94 -30 67 7.86\n222 500.3 500 1 -35 68 8\n' > lift.cam
./canvas-view lift.scene lift.cam 128 audit
OMP_NUM_THREADS=4 ./canvas-view lift.scene lift.cam 864 > two-frames.rgb
python3 canvas.py Bridge.paint old.scene --density 8
python3 compare-oil.py old.scene 211 222
make test-free-surface test-oil test-material
```

Use `surface3d` after `oil_solver 2000` before painting. The [3E path](OIL.md) remains the default for existing oil scores. The replay reader supports MPC4, MPC5 and MPC6.

## What moves

1. **Local transfer.** At a rising, wet contact that releases, the solver withdraws oil from the loaded link and the adjacent film. A finite, stratified patch of material points inherits pigment, binder and volume. The rest of the panel keeps its existing height-field solver.
2. **Motion and stress.** Each rod step has two to eight particle substeps. A neighbor sweep drives a three-pass position-based poly6 density projection, short-range exclusion and capillary attraction. Extensional drag resists sudden neighbor separation. Its reference updates every substep. XSPH velocity smoothing uses a shear-dependent weight. Binder structure evolves with local shear.
3. **Wetting and breakup.** The moving source link and the triangular film supply separate adhesion conditions. A bounded contact-angle law uses local film coverage and normal contact-line velocity. It changes the spreading impulse and footprint. Neighboring packets can join and exchange momentum. A connected-component test finds which regions still span brush and film. Separated material transfers back at the boundary it reaches. The last gesture step settles any remainder.
4. **Geometry.** Compact particle kernels form a common scalar field per nearby group on a terrain-following lattice. Marching tetrahedra closes the film interface with a cap that follows the same lower triangles as the camera. The solver finds an isovalue by integrating the filled fraction of linear tetrahedra. A separate signed triangle integral checks the resulting mesh, including the hidden cap. Both measurements use the parcel inventory as the target. No end spheres are added.

A board unit is 0.25 mm. Nominal particle spacing is 27 µm and the reconstruction pitch is 15.625 µm. The material parameters and adhesion coefficients are experimental. Film-to-3D exchange, numerical damping, limited resolution, source-link adhesion and end-of-gesture settlement are approximations. A thin neck may still break into small droplets. Intersecting a solid bristle can hide some of the reconstructed surface. The volume test does not subtract solid occlusion or validate contact angles, timing or rheology against real oils.

## What the volume test measures

The earlier 3E renderer joined round-ended capsules. When a segment shortened, the caps could occupy more volume than the cylinder calculation allowed. The comparison samples the **union** of all old capsules above the film at 5 and 2.5 µm pitch, counting overlaps once. It estimates old inventory from the saved radii and effective lengths. The new check integrates the closed mesh directly. Both refer only to the local 3D oil. Each version has its own inventory because transfer and breakup differ.

| Recorded take | Model | Tracked oil (nL) | Geometric volume (nL) | Ratio |
| --- | --- | ---: | ---: | ---: |
| Liner, frame 222 | 3E | 5.530 | ≈14.121 | 2.55 |
| Liner, frame 222 | 3E.1 | 3.268 | 3.268 | 1.00 |
| Filbert, frame 667 | 3E | 9.071 | ≈20.487 | 2.26 |
| Filbert, frame 667 | 3E.1 | 32.409 | 32.409 | 1.00 |

Across these runs the largest relative mesh discrepancy was below 0.00004% over 257 liner and 701 filbert frames with active parcels. The older geometry was sampled at nine selected frames. The separate brush, film and particle inventory check reported a relative error under 0.00006% on either new run. Floating-point results and topology can vary with the compiler and hardware. `test-free-surface.py` also checks empty, separate, coincident, tilted and tapered fixtures. `test-oil.cpp` checks two release sites and inventory across substeps of a controlled lift.

## Recorded data

MPC6 replaces the final capsule block of MPC5 with a count and eight little-endian floats per particle. They are XYZ in board units, volume in cubic board units, RGB on a 0–255 scale and wetting angle in radians. Access these via `canvas.frames(path, telemetry=True, filaments=True)`. Statistic 9 counts new patches and 10 counts decreases in the number of spanning components, including mergers. The same site can connect repeatedly. The log's overlap count is the number of cross-packet neighbor encounters. Repeated encounters contribute again. Input, brush, film and residual totals in the LOCAL line use the film inventory unit of 2.1875 nL.
