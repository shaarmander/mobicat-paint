# Inside an oil brush · Milestone 5

This opt-in Linux build models each accepted hair from its root to the painted tip. The film ends with *Poppies*, an original 57-stroke oil study. Its composition, paths, pigment changes, pressure and brush roll are written in [poppies.py](tuft/poppies.py). The camera follows the same 3D rods that transfer oil to the canvas.

The numbers here use the original packed solver. [Milestone 5.1](COUPLING.md) adds joint constraints to the packed brush by default. The commands below select the earlier model for reproducibility.

## Run it

Use a C++17 compiler with OpenMP, Git, Make, Python 3.10+, NumPy, SciPy, Pillow, FFmpeg with libx264 and DejaVu fonts. The film and intermediate scenes use about 2 GB. Run from the repository root in a clean output directory.

```sh
make tuft test-tuft
MOBICAT_COUPLING=previous OMP_NUM_THREADS=5 make tuft-film
MOBICAT_COUPLING=previous python3 -m tuft.audit build/tuft --sweep
```

The first command builds the packed profile and runs CPU tests. The second produces `build/tuft/films/Brush-Mobile.mp4` and `Inside-an-Oil-Brush.mp4`. The optional third command adds three sensitivity checks to `build/tuft/audit.json`. For just the painting, run `MOBICAT_COUPLING=previous python3 -m tuft.poppies build/tuft-study`. Each take saves the score, spatial stream, heights, camera, and native counters. The music and brush sound are synthesized.

## RTX 5080

The shared [contact kernel](tuft/kernel.h) compiled to a native `sm_120` cubin with NVRTC 12.8. This development host had no NVIDIA device. GPU execution, agreement and speed remain unverified. On an RTX 5080 with a compatible Linux NVIDIA driver, run the following commands. Skip the pip command if a suitable system NVRTC is available.

```sh
python3 -m pip install nvidia-cuda-nvrtc-cu12==12.8.93
make test-tuft-cuda
MOBICAT_COUPLING=previous make tuft-film BACKEND=cuda TUFT_DIR=build/tuft-gpu
```

The test first compares 144 link results for two kernel launches. It then runs a full round stroke on both backends and checks geometry, mass balance and gross deposition with a 5% tolerance. See `build/tuft-test/compare.json` for wall time including startup, transfers and I/O. Use `python3 -m tuft.bench build/tuft-large --name filbert` for a larger load. No FPS or speedup is assumed.

For an existing packed score, switch between `MOBICAT_BACKEND=cpu` and `MOBICAT_BACKEND=cuda` without changing hair count, paint resolution or motion. Set `MOBICAT_CUBIN` to override the path. Use `CUDA_VISIBLE_DEVICES` to select the GPU. A missing kernel or driver fails explicitly. Legacy scores continue to run on CPU.

Only contact detection, friction and bridge forces run in the device kernel. The host builds bins, integrates rods, exchanges liquid, solves the film and renders. Device buffers persist, but link data still crosses the bus each tick. The next performance experiment should time grid construction, transfers and contact computation separately before moving the remaining work.

## Five changes

| Stage | What runs | What to inspect |
| --- | --- | --- |
| 5A | [Packing](tuft/pack.h) proposes displaced triangular rows and rejects overlapping disks at the clamp. Diameter, stiffness, trim, taper, wear and material vary per hair. | The fine liner starts with 19 hair roots and zero intersections. The old five representative fibers have seven intersecting pairs. |
| 5B | [Bundle](tuft/bundle.h) assembles swept boxes and bins for the 24 links per hair. Each worker gathers forces in a fixed pair order. | The split filbert has 30,240 active links and runs 175 ticks. Root spacing is preserved when the ferrule tilts. |
| 5C | Oil inventory sets an equivalent wet shell. Overlapping shells can attract and reduce sliding resistance. Each link proposes its strongest liquid connection for conservative exchange. | The round transfers 0.963 µL cumulatively between hairs. With cohesion zero, the same loaded stroke transfers zero internally. Oil may be counted again when it moves through another link. |
| 5D | [Oil coupling](tuft/physical.patch) samples the swept tapered radius and pressure-dependent release without the old minimum paint patch. Contact projection searches the link arc when the linear correction fails. | Check the separated strands in the liner and the lower edge of the round. The viewer uses the recorded radii. Its optically saturated shell is a shading assumption. |
| 5E | [Metrics](tuft/metrics.py) reads deposited oil independently of camera lighting. [Audit](tuft/audit.py) checks recorded roots and counts nearly vertical upward segments. | Compare the pressure sweep below and inspect the limitations. |

### Recorded CPU takes

The presets are synthetic. Counts depend on dimensions, accepted diameter samples and the order in which tools are made. They are estimates for the modeled bundle. We have no microscopic counts from the actual brushes.

| Single-brush take | Previous count | Packed count | Ferrule width | Nominal hair diameter | Oil grid pitch |
| --- | ---: | ---: | ---: | ---: | ---: |
| Sable liner | 5 | 19 | 0.375 mm | 55 µm | 15.625 µm |
| Nylon round | 18 | 276 | 2.55 mm | 118 µm | 31.25 µm |
| Mixed filbert | 52 | 1,260 | 10.425 mm | 133 µm before material variation | 62.5 µm |
| Nylon flat | 83 | 1,616 | 15 mm | 150 µm | 31.25 µm |

Packed root checks found no intersections in these takes. Hair contacts are compliant. The worst predicted moving overlap in the filbert reached 129 µm before force correction. This is close to one hair diameter and remains a significant weakness. The check for straight-up segments caught an earlier projection failure in 58 filbert frames. Zero were observed in the revised captures. That check alone cannot guarantee perfect nonpenetration.

The count of 19,965,288 link updates in *Poppies* includes all 57 strokes. The input was 4.593 simulated seconds of motion. The CPU capture took about 50 seconds with four OpenMP threads while other jobs shared the machine. That excludes camera rendering and encoding. The image is a 34.25 mm view sampled from a 62.5 µm oil grid. Output pixels and independent paint samples are different quantities.

### Physical comparison

[O. Ranquet and colleagues, Nature Communications 14 (2023), Fig. 3](https://www.nature.com/articles/s41467-023-36859-5/figures/3) report Rz of 59 ± 6 µm for the oil-only blue paint. [Ranquet's experimental methods, pp. 33–34](https://publikationen.bibliothek.kit.edu/1000162025/151394380#page=52) describe a 15 mm flat at 60° to hot-pressed paper, 20 mm/s and triplicate 20 × 150 mm strokes. The journal text describes dry layers while the thesis describes profiles of fresh paint. The reference photograph shows a wider band with finer parallel lines than our simulated swatch.

The test uses that nominal brush width, angle, speed and 32% solids on rigid primed weave. The simulated hair lengths, loading, binder, pressure ramps and stroke distances differ. Our wet relief proxy averages five 2 mm peak-to-valley ranges on each of nine cross sections near the stroke center. Width spans the first to last sample above 5 µm. Neither metric reproduces the confocal protocol.

| Travel | Pressure command | Painted width | Mean film | Relief proxy |
| ---: | ---: | ---: | ---: | ---: |
| 5 mm | 0.45 | 15.38 mm | 50.2 µm | 45.8 µm |
| 5 mm | 0.68 | 15.24 mm | 45.3 µm | 43.6 µm |
| 5 mm | 0.85 | 15.24 mm | 29.1 µm | 26.7 µm |
| 20 mm | 0.68 | 15.28 mm | 61.3 µm | 24.7 µm |

Increasing travel at the same pressure reduced the center relief substantially. The engine needs a controlled, repeated comparison with the same brush, formulation, substrate, timing and scan settings before using it for physical prediction.

## Agent and score interface

```python
from pathlib import Path
from tuft.session import PhysicalEasel
from practice.brushes import Move

with PhysicalEasel(Path("build/tuft-example"), side=48) as easel:
    text = Move("tip", speed=95).gesture([(484, 500), (516, 500)], "af3b26")
    trial = easel.look(text)
    if trial.deposit > 0:
        easel.apply(text)
    easel.look().image().save(easel.folder / "study.png")
```

Use a new folder for each session. This low-level gesture uses global board units of 0.25 mm. The high-level `mark` planner inherits Milestone 4 calibration and needs new swatches to predict packed widths accurately. The Python preview session uses one CPU thread to keep forked trials isolated. Use CUDA for committed strokes and ordinary observations. Never fork a live device context.

The native command `tuft packed` goes after `oil_solver` and before priming or selecting a brush. Optionally pass the mean diameter and length in millimeters as in `tuft packed 0.15 15`. The rack uses geometry in place of the legacy `fibers` hint. Counts above 16,384 and impossible dimensions are rejected. To replay the original representation use `tuft legacy`. When invoking the native viewer directly set `MOBICAT_PACKED_VIEW=1` for packed captures. The supplied camera scripts set it for you.
