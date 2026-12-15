# How a brush shares a load · Milestone 5.1

Push on one hair and watch its neighbors. As the shafts touch, each hair bends according to its own stiffness and trim. A wet pair also resists sliding and separation. The solved positions determine which bristles reach the ground, how much the rod bends, and where it leaves paint.

## Reproduce the experiment

Use Linux with Git, a C++17 compiler, OpenMP, Make, Python 3.10+, NumPy, SciPy, Pillow, DejaVu fonts and FFmpeg with libx264 and AAC. Allow several minutes of CPU time and about 2 GB of disk for the full set. The small regression suite skips the large strokes.

```sh
make test-coupling test-tuft
OMP_NUM_THREADS=5 make coupling-film
```

Look in `build/tuft-contacts` for the matched score files, native geometry, brush cameras, oil profiles, logs and `Contact-audit.json`. The `films` directory includes `Shared-Load.mp4` and a smaller baseline H.264 encode. Use a fresh directory with `CONTACT_DIR=build/tuft-another` to keep more than one run. The film follows two simulated 3D strokes, with a side view of the dry test and cuts through the moving filbert and flat. Red marks intersecting hair solids in that plane. The music and brushing sounds are synthesized.

The [packed oil profile](MILESTONE5.md) enables the joint solve automatically. Select `MOBICAT_COUPLING=previous` to run the earlier packed model. Both paths use the same 24 links per strand and the same swept force and liquid exchange calculations. The older `tuft legacy` brush and the regular studio are unchanged. `MOBICAT_AUDIT_CONTACTS=1` enables two extra geometry scans per step. Unset the variable to skip them.

## Push the first of seven dry fibers

[The bench test](tuft/probe.cpp) uses seven 4 mm rods of diameter 125 µm with 2 µm gaps. It ramps a 0.18 mN sideways load onto the first tip only, holds and then releases it. All roots stay clamped. There is no canvas. A control with inter-hair forces disabled leaves the six unloaded tips stationary.

| At 90 ms | First tip | Seventh tip | Seventh / first |
| --- | ---: | ---: | ---: |
| Previous packed model | 136.86 µm | 41.25 µm | 30% |
| Joint solve | 76.85 µm | 64.56 µm | 84% |

Load sharing reduces the first tip's travel while moving the last tip farther. The worst shortfall in horizontally projected tip spacing over the entire sequence drops from 32.68 to 0.10 µm. At 220 ms all seven tips in the new run are within 0.7 µm of their starting positions. This is a synthetic mechanical test. The displacement ratio is specific to this brush, load and timing.

## Four matched wet strokes

The [comparison script](tuft/comparison.py) checks for identical score bytes, poses, root positions and radii across the pairs. The audit measures overlap at the point of paint transfer and again after oil transport and final contact correction. The figures below are maximum penetration depths in microns. The scans include initialization and every 1 ms step, 844 checks per stage per solver across the four strokes.

| Brush | Hairs | Previous at transfer | Joint at transfer | Previous after oil | Joint after oil |
| --- | ---: | ---: | ---: | ---: | ---: |
| Liner | 19 | 28.38 | 0.72 | 28.38 | 0.33 |
| Round | 276 | 91.60 | 0.84 | 91.60 | 0.70 |
| Filbert | 1,260 | 129.32 | 6.78 | 129.32 | 0.88 |
| Flat | 1,616 | 124.28 | 109.39 | 124.28 | 85.22 |

**The dense flat still jams at the tips.** In 120 saved frames there were 4,654,080 segment samples per run. Samples deeper than 10 µm fell from 1,102,829 (23.70%) to 172 (0.0037%). Of those 172, the last link accounts for 170 and the penultimate link for two. The deepest overlap in the recorded geometry was 38.97 µm. The live instrument caught the much larger peak between saved frames. The replay alone would understate it.

The same flat now leaves 1.47 µL gross compared with 4.53 µL previously. On nine transverse sections, mean depth in the central 10 mm drops from 45.3 to 13.3 µm. Coverage above 5 µm there drops from 100% to 84%. The full width above that threshold increases from 15.24 to 16.60 mm. See [the profile definition](tuft/metrics.py). The dense flat was the most expensive paired stroke. Capturing its quarter second took 448 seconds on a shared CPU with five OpenMP threads and both extra scans enabled. Timings include writing the scene and exclude film rendering.

The filbert deposits 1.95 µL in the new stroke, down from 3.41 µL with the old solver. That is gross deposition before pickup. The same pressure command produces a different force distribution and mark. Recheck paint loads and widths before reusing a calibrated painting score. The numerical tests measure internal consistency. A physical calibration would require a real brush, matched load history, and measured deflections and film profiles.

### Time step sensitivity

A separate run of the liner gave 0.008335, 0.007359 and 0.007363 µL gross deposition at 1, 2 and 4 kHz. The latter two volumes agree within 0.05%, while the 1 kHz figure is about 13% higher. Forces and pickup still vary. This one check cannot establish convergence for the other brushes. The 1 kHz comparison keeps the time step fixed across both versions.

## How the contact solve works

1. The [existing kernel](tuft/kernel.h) computes swept contact forces, sliding friction and candidate liquid bridges. The rod integrator predicts individual bends. The engine keeps the unconstrained shape in the new handle frame so ferrule rotation alone does not count as slip.
2. A [moving spatial grid](tuft/separation.h) finds nearby tapered segments, including contacts between points in the interior of two links. The distance calculation minimizes centerline separation less the two local radii. The live solve and the offline reader use this same distance routine.
3. The [constraint solver](tuft/coupling.h) alternates sweep direction. Pair corrections are transverse to the mean tangent and weighted by mobility. A smooth compact kernel spreads bending across neighboring nodes while the first edge stays fixed. A bounded wet drag term opposes slip and opening when both shafts carry paint. Cohesion zero disables the added drag. Every pass restores link lengths and resolves the canvas constraint.
4. After 14 passes, the engine recomputes bending strain on the affected rods before transferring oil. It performs six more passes after the oil update, recovers hinge angles from the solved centerlines, keeps the twist and damps high-frequency bend. Both stages can spend extra iterations on stubborn contacts. Their finite budgets leave residual overlap under heavy compression.
5. In the native log, `max_overlap_um` is a prediction from the force stage. Use `paint_peak_um` and `settled_peak_um` for the two audited peaks. The optional [replay inspector](tuft/inspect.cpp) builds a fresh grid directly from saved positions. Each saved segment contributes just its deepest overlap. Both segments of a pair can contribute. The stored frames sample only part of the full time history.

The force stage can use the existing experimental CUDA path with `make coupling-film BACKEND=cuda`. The joint corrections, support and oil still run on the CPU. The contact kernel compiles for sm_120. This study ran on CPU and gives no GPU timing. Contact projection is iterative, with approximate bending and fluid drag. It does not guarantee continuous nonintersection between steps.
