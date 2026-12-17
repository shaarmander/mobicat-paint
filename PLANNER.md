# Planning wet passages

See [the default workflow](PAINTING.md) for adaptive budgets, presets and new subjects. The comparison below records the two historical Amberlight editions before the per-hair upgrade. See the workflow for the pinned checkout that reproduces those editions.

## Same sitter, two approaches

| Recorded quantity | Original | Wet study |
| --- | ---: | ---: |
| Committed gestures | 1,214 | 525 |
| With a fresh load | 1,130 | 432 |
| With no fresh load | 84 | 93 |
| Fresh volume deposited (µL) | 9,231 | 2,855 |
| Existing paint returned by loaded brushes (µL) | 107 | 234 |
| Median local contrast reduction on accepted softening passes | 9.3% | 16.0% |
| Mean loaded contacts per canvas cell | 4.75 | 4.22 |

Run `python measure.py .` in each completed work directory or inspect material.json. Volumes refer to the simulated 250 mm canvas. The same paint can travel more than once. A contact means the brush reached a cell, even when an outer bristle deposited little. The broader gestures still overlap substantially. Stroke count alone overstates the reduction in overlap. These measurements describe this pair of simulations. The composition, palette and authored marks also changed, so this comparison cannot isolate any single parameter.

## Direct painting

For Amberlight the direct_oil profile sets nine thin strokes into an immobile tinted ground. A turn stroke both deposits and picks up pigment. Pressure, exchange, remaining mobility and fresh charge control the lift. The amount of the previous surface left accessible depends on the new application thickness. A comb stroke adds gaps between bundles. Both modes deliver less pigment at the edges and at lift-off. Color picked up by one bristle group travels forward in its own reservoir. A wiped detail brush reserves a few firm shapes for eyes, nose and whiskers.

This is a stylized approximation. The drawing is still built in anatomical sections, and a set ground is an explicit shortcut. The thresholds and pickup coefficients are artistic controls. The ledger measures material movement, which can include same-color transfers. It cannot measure how convincing the result looks.

## Decisions

The planner uses geometric rules and a forward simulation. It needs an ordered sketch of the painting. The study samples colors from a generated photo before planning. Stroke order and path guides are authored. The solver never compares its results against a target image.

1. The drawing defines the brush and preserves the ordering of overlapping marks. The oil planner in studio/painting.py identifies blocks, modeled planes, scumbles and accents. It preserves the loaded paths. A scumble is a lighter, broken application over a related wet color. Narrow accents use a separate, fully wiped brush with low pigment pickup.
2. For each eligible broad stroke it searches the last nine marks of the passage for a neighboring strip of compatible color and width. It looks for sustained overlap on the same side of the path, then builds a tapered oblique sweep from the new color toward the older one. Isolated shapes, large gaps and designated hard passages receive no extra sweeps. Styles are assigned by the study in session/plan.py. Use atmosphere for broad soft transitions, model for shorter feathering and hard for protected silhouettes.
3. The CPU solver in session/strategy.inc checks pigment left on the brush before each modeled reload. The cleaning rule compares the retained spectrum against the proposed color or the actual surface at entry. It can keep the load, wipe 42% or 82%, or fully clean the brush.
4. For each softening proposal, the solver snapshots the affected canvas, exposed oil, backing, brush reservoirs and mass counters. It evaluates three candidate settings using the same bristle, transfer and pressure-flow routines as the completed painting. The original state is restored after each trial. Stronger settings increase pressure and exchange and reduce travel speed. Each trial starts with zero fresh paint. A candidate must both lift and return pigment, change the surface and reduce directional contrast. Blend strokes must reduce local contrast by more than 5% and feather strokes by more than 1%. The shift threshold is 0.12 in the solver score. If no candidate qualifies, no contact, paint, wipe or painting time is committed.
5. The score penalizes excessive color drift and disturbance at the sides of the brush. Blend and feather passes seek different amounts of softening. The solver repeats only the winning pass on the live surface. The reel shows eight strokes with a measured fresh load. The solver records contact time per cell and the actual surface before and after the stroke. The near camera uses those times to reveal the new surface under the bristles. The renderer interpolates the two palette colors across the bristle bundle and adds an approach and release for complete strokes. Longer sweeps enter or exit the frame in contact.

The local edge score uses the root ratio of summed squared nine-band contrast before and after the stroke, measured approximately 0.67 mm along the direction of travel at contacted samples. A ratio below one means a softer local transition. This is a planning metric, not a perceptual rating or a real-paint calibration. The three settings, thresholds and style assignments are design choices. Film compression, brush shading and subsequent covering strokes can make fine differences difficult to see.

## Results for this study

Run `python test_decisions.py` in the completed portrait directory to check the recorded counts, median edge reduction and simulated volumes. The bundled wet portrait has a budget of 525 gestures. The explicit brush sweeps through the ear, chest and muzzle undergo the same three trials as automatically proposed paths. The rake uses a broken charge across the brush to suggest tufts of fur. Eight recorded contacts appear in the reel. See session/select_shots.py for the selection rule and work-amberlight-wet/macros.json for their indices.

## Inspect and test

Each completed work directory contains proposals.jsonl, decisions.csv and marks.jsonl. The decision rows follow proposal order. A negative index means the solver declined the proposal. Nonnegative indices correspond to the committed film, trace.csv and balance.csv. The origin field points to a zero-based source stroke. The selected field is the winning setting numbered 0–2, -1 for a regular mark or -2 for a declined pass. The per-stroke motion coefficients and times are stored in decisions.csv.

Run `python -m unittest studio.test_painting studio.test_routing studio.reel15.room.test_room` in the repository root after building. In a portrait work directory, run `python test_decisions.py` on a completed portrait and `python test_rollback.py` for a blank-area rejection test. The latter compares the actual film data, material maps, committed marks and paint ledger against a run without that proposal. Run `bash compare.sh` to reproduce the underlying wet-paint transport tests.

To use another composition, supply stroke dictionaries in quarter millimeters with the same color and brush schema. The general planning function accepts a custom budget and per-passage styles. The studio edit still uses eight featured contacts. Choose close-ups that survive planning and adjust pose.py for a new composition. Clean mode does not require macro cameras.
