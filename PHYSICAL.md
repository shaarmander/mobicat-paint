# Painting with a sketchbook and a physical brush

Use the normal easel build on Linux with a C++17 compiler, OpenMP, NumPy, SciPy and Pillow. Start with a small study. The 6000 × 6000 solver uses several GB of memory even for a small patch. Use a separate drawing filename for each version you want to keep. Rebuilding the same name and style reuses its work directory.

## Run the oil study

```sh
make test-physical
python -m studio.sketchbook replay work-current-wet
```

[Current](examples/current.json) pours a blue band, pulls warm paint across it, carries the mixed color into a lower edge with the unloaded round brush and catches the rim with a liner. The test renders the painting, writes a crop, and compares independent one-thread and five-thread runs with extra material controls. The replay command independently reconstructs the 6K canvas from the saved proposals and checks its SHA-256.

Open `work-current-wet/review.png` to inspect the simulation at native resolution.

Every `rebuild.sh` painting uses the same oil solver, including the bundled Amberlight studies. The wet and layered presets change planning. The `physics` object only sets material defaults. The old preview flag `--physical` is accepted for compatibility and has no effect. The easel preserves authored order. The planner can still propose additional softening passes.

```sh
bash rebuild.sh still --input examples/tide.json --atelier
(cd work-tide-wet && python check_atelier.py)
```

Open `work-tide-wet/inspect.jpg` to review the result.

The palette meters tube paint onto individual hairs. Use direct loads for a stream because the palette accounts only for brush dips. The palette requires a custom wet study. Direct loads work with both presets.

## Keep an editable history

Decide on the subject, the order of the masses and the places where an edge should disappear. Record why each stroke belongs. A sketchbook is a single-writer JSONL file. Start with a fresh path.

```python
from studio.sketchbook import Sketchbook

book = Sketchbook("horizon.jsonl")
book.start("Keep the horizon soft and the sky quiet")
book.add("light", "Pull a narrow reflection across the water",
         part="Water", tool="filbert", paint="edd29a", load=52,
         pressure=.83, path=[[310,530,9],[470,520,42],[665,535,3]])
book.note("The first pass draws too much attention to the left edge")
book.edit("light", "Let the highlight break up", load=24, action="manual")
book.export("horizon-first.json", revision=2)
book.export("horizon.json")
```

`book.remove(key, reason)` removes a mark from later revisions. Reopening the same path continues the journal. Each operation counts as a revision, including notes. A revision replays the full prefix of the decision history. The observation and the decision remain separate from simulated marks.

```sh
bash rebuild.sh still --input horizon.json
python -m studio.sketchbook review work-horizon-wet --box 280 420 730 630
python -m studio.sketchbook export horizon.jsonl other.json --revision 2
```

Review writes `review.png` and `review.json`. Pass `--reference reference.jpg` to put a matching reference crop on the right. Use a registered reference with the same composition. The four box values are left, top, right and bottom in 0–1000 board coordinates. A reference only enters this inspection command. Review reports value percentiles, strong edges, and marks whose conservative bounds intersect the box. It reports the full volume of those marks. It does not estimate how much paint fell inside the crop.

The report groups paths by passage and measures bend, length, width, directional alignment and repeated shapes. The repetition flag means at least three out of five similar marks in a group of five or more, based on quantized size, direction and bend. Parallel strokes may be intentional. Inspect flagged areas and write down what the next pass should change. The report never adds a stroke.

## Calibrate a brush

```sh
python -m studio.sketchbook calibrate swatches.json
bash rebuild.sh still --input swatches.json
```

Read `work-swatches-wet/calibration.json` beside `inspect.jpg`. The twelve independent pulls vary pressure across four brushes. Effective width is contact area divided by authored travel, so the tips of the stroke count. Delivered volume comes from the native balance ledger. These are simulated swatches.

## Material controls

Set defaults under `physics` or override them on a mark. Give an individual pour an `action` of `pour`, a single hex `paint`, a positive `pour_ul`, and a path with width in quarter millimeters. The stream follows the path and distributes the metered volume along its length. A short path makes a drop. A path clipped at a boundary deposits its whole dose on the visible portion. The 3 mm depth guard rejects concentrated streams outside the thin-film model.

| Key | Default | Meaning |
| --- | ---: | --- |
| flow_s | 0 | Seconds of local settling immediately after this mark, up to 5 |
| tilt_deg | 0 | Board angle from horizontal, up to 90 |
| downhill_deg | 90 | Downhill direction clockwise from screen right |
| viscosity_pa_s | 6 | Plastic viscosity of the settling film |
| yield_pa | 2 | Threshold for gravity and capillary flow in pascals |
| surface_tension_n_m | 0.032 | Surface tension for curvature pressure |
| density_kg_m3 | 1250 | Density of the exposed film |
| lift_mm | 0.18 | Lift distance over 4.8 ms, zero disables the particle patch |

The settling settings apply to the exposed mixture in the active window. Brush shear still uses the existing `body` and pressure controls. The existing `wait_s` advances drying before a stroke. It does not request settling. The solver runs a local patch with a 4 mm margin and closed edges, up to 300,000 coarse cells. Paint farther away remains in place. Each face uses yield-limited Bingham flux, curvature pressure, gravity and age. The 0.25 mm grid carries nine pigment inventories. Only the changed film is remapped to native samples. The limiter protects against large steps. Frequent limiting makes the simulated speed approximate. A pour models deposition and subsequent sag. It omits the airborne stream, splashes and runoff beyond the canvas.

## How the oil solver works

The eight-joint rods feed pressure and tangential drag into the same contact pass that deposits paint. One wet reservoir follows each simulated hair. A native contact sample exchanges with its dominant rod. A wet flat stretched wider than the ferrule can bridge neighboring tips. Blade and cloth retain 64 lanes. Long pulls above eight million hair-by-travel samples need splitting.

Active 8 × 8 contact blocks receive six vertical fluid slabs. At release, up to 48 distinct wet tip sites per gesture exchange paint through short local particle bridges. They use the same density projection, capillary attraction and viscous resistance as the standalone 3E.1 study. The easel uses a local flat boundary and a simplified tip trajectory. It returns the nine-band mixture to hair and canvas according to the resulting particle split. It does not evolve a full 3D free surface over the entire board. The coefficients have not been calibrated against measured oils.

`plan.json` identifies the solver as `per-hair-oil-v1`. The `physics.csv` file records reservoir counts, loaded hairs, active blocks, bridges, parcels, exchange, substeps and limited faces. Transport is cumulative volume crossing coarse faces. Signed moments report the direction of transport before subcell smoothing. `balance.csv` and the solver log audit fresh paint, retained loads, waste and pigment. `journal.jsonl` joins each proposal with its decision and, for accepted marks, the actual controls and material records.

For verification keep `journal.jsonl`, `plan.json`, `replay.json` and `native.sha256` together. Run replay from the same source revision and environment. It rebuilds the solver in a temporary directory, includes declined proposals and compares the resulting PPM bytes. It checks reproducibility on that build. It cannot prove how the author chose coordinates or colors. Changing hardware, compiler or math libraries can alter borderline decisions.
