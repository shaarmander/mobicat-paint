# Learning the brush · 4A and 4B

An artist specifies a path, colors and three desired widths. A calibrated controller looks up a similar mark, compensates for measured drift and emits timed ferrule controls. The 3E.1 oil solver paints the result. The included catalog works offline. No finished image enters the planner.

## Make a first mark

Use Linux, GNU Make, Git, g++ with C++17 and OpenMP, Python 3.10+, NumPy and Pillow. Use a fresh directory for each run. The optional film also uses SciPy, FFmpeg with libx264 and DejaVu fonts. Run commands from the repository root.

```sh
make practice
python3 -m practice.plan blue.paint --widths 2.25 2.25 2.25 --ink 183b70 \
    --path '[[477,497],[488,500],[501,501],[514,499],[526,494]]'
./practice-paint 1000 /dev/null meter oil < blue.paint > motion.csv
make test-practice
```

In this example the book recommends a nylon filbert rolled through 60 degrees. Read the predicted widths as a guide. The measured marks depend on path curvature, the current brush and what is already on the canvas.

The practice executable applies [the portrait oil profile](practice/portrait.patch) in a temporary build tree, leaving the regular canvas executable and the studio defaults alone. It uses the Night Watch brush sizes, optical layering, contact footprint, arm response, lift eligibility and recent-tile relaxation. It uses the standard 3E.1 clock, camera and inter-stroke approach. Ground, brush geometry, solver rate and surface sampling are fixed during calibration. The previous painting and the new short sketch have different scores.

## Use it from an agent

```python
from pathlib import Path
from practice.plan import PracticeBook, Intent
from practice.takes import capture

book = PracticeBook("practice/learned.json")
wish = Intent((3.2, 2.5, 1.15), ground="dry")
plan = book.plan(wish, [[481,505],[490,502],[501,498],[511,496],[519,495]])
print(plan.source, plan.move, plan.predicted, plan.warnings)
capture(plan.paint("cd541c", tempo=20), Path("curl.scene"))
```

Use board coordinates from 0 to 1000. One unit is 0.25 mm. Widths are millimeters at approximately 20%, 50% and 80% along the path. The optional fill fraction favors a continuous or broken interior. An edge preference of `left` or `right` favors less local variation in that bank's position along a practice pull. The screen Y axis points down. Pin a named brush if the composition requires it. Choose `dry`, `wet` or `ridges` for the surface. The last two use a 24 mm square blue test patch at the center of the board when generating an isolated score.

To place many marks on the same panel, pass the combined `plan.actions(...)` strings to `practice.brushes.score` once, as in [Sunbeam](practice/nap.py). The artist can retain the paint already on a brush with `service=False`. The default is a fresh load. Setting `split=True` and supplying a second color selects a measured, two-color dry pull. The new native command `side_dip a64321 0 f5ac32 1.7` charges the negative and positive sides of the actual tuft separately. Move the seam between −1 and 1. The two halves share the normal dose limit.

This Python interface runs beside the earlier studio API. It leaves subject, mark order, palette, rests, tool cleaning and critique to the artist. Its predictions come from a finite table of similar gestures. The plan reports poor matches and extrapolation. It has no learned value or composition model.

## Repeat the experiment

```sh
make practice
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=4
mkdir study
python3 -m practice.train study/skills -j 4
python3 -m practice.pack study/skills study/compact.json
python3 -m practice.check study/compact.json study/validation -j 4
python3 -m practice.gallery study study/Brush-Book.html
python3 -m practice.takes study/validation study/film
python3 -m practice.nap study/compact.json study/sunbeam
python3 -m practice.portrait study/sunbeam
python3 -m practice.movie study
```

Use fewer workers on a small system. Allow roughly 1 GB RAM per worker and 2 GB of space. The study worker prepares one tight, primed linen mesh and forks an isolated process per trial. A read-only observation copies color and height from a 384 × 384 material window at 62.5 µm spacing. The brush, oil inventory, random sequence and clock are reset by process isolation. Every trial retains the engine's volume audit.

- 351 exercises use nine brushes. Pressure, speed, tilt, roll, taper, two-color loading, depletion and surface conditions vary. Three-pull depletion exercises track pickup and remaining oil. Large brushes repeat in place. The compact controller omits these nine diagnostic sequences.
- 48 additional straight strokes measure the start and end of a visible mark on dry ground. For a matching small brush and pressure profile, the controller shifts each endpoint using interpolated measurements and one correction for the changed travel distance. The calibration covers commanded lengths from 1.5 to 6.5 mm. Predictions below that range use a bounded correction.
- The catalog carries a hash of the engine, profile, motion and measurement sources. Rebuild and recalibrate after changing them. Swatch images stay in the full book. The compact version ships numeric observations and gesture parameters.

## What the numbers measure

The 16 test requests use new paths and colors. The control chooses the closest nominal diameter and a basic pressure profile for an even, tapered or swelling mark. The calibrated method ranks recorded moves by width error, fill and continuity, optionally including edge variation. It corrects lateral drift along the requested path. Both use the same oil, ground and camera for each pair. Presentation time is normalized to stroke progress.

A cross-section counts as painted where the unlit RGB change exceeds 20% of the available pigment-to-ground contrast, with a minimum contrast denominator of 22. The measured width spans the outermost visible deposits, including any internal gaps. Each section uses the median of three neighboring slices. Average the three sections near each requested position and take the absolute difference from the desired width. Each controller has 48 equally weighted errors. Subcell interpolation helps thresholding. It does not increase the native sampling density.

On the reference run mean absolute error fell from 0.752 to 0.204 mm. Fifteen marks improved. The broad red taper went from 0.197 to 0.292 mm error. Its end came out too wide. The independent tip test in `make test-practice` uses five new lengths and the same small sable brush. Maximum absolute endpoint error fell from 1.344 to 0.094 mm.

These are simulation results on a small authored suite. They measure control of visible width and endpoints. They cannot establish artistic quality, real oil accuracy or superiority over an experienced painter. The 80-mark sketch uses new paths and width requests. Its practice estimates use a dry ground as a starting point, even where later marks overlap wet oil. Sound in the film is synthesized.
