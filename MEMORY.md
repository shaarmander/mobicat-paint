# Brush memory and arm motion

The engine has two independently switchable features. **Named brushes** retain paint and fiber state across timed gestures. The **motor controller** moves the brush through a planar chain with four joints. Existing scores still default to fresh brushes and direct motion.

## Try the studio

Run `make studio`, choose **Blank canvas** and leave **Capture stroke timing** enabled. Select **Normal** under **Arm response**, then check **Keep paint between strokes**. Drag several times. Each width selects a separate brush, automatically loaded on first use. Changing color only updates the palette. Click **Dip** to add the selected pigment, **Wipe 80%** to leave some wet paint, or **Rinse** to remove both wet and dried pigment. Dip after a rinse. Undo and redo also cover these operations. Simulation runs after pointer release.

## Reproduce the experiments

From the repository root on Linux with Make, C++17 and Python 3.

```sh
make
(echo 'motor normal'; cat Memory.paint) | ./mobicat-paint 1000 memory.ppm still oil memory.csv
(echo 'motor normal'; cat Carry.paint) | ./mobicat-paint 1000 carry.ppm still oil carry.csv
./mobicat-paint 1000 reach.ppm still oil reach.csv < Reach.paint
./mobicat-paint 1000 direct.ppm < Turn.paint
(echo 'motor loose'; cat Turn.paint) | ./mobicat-paint 1000 loose.ppm still oil loose.csv
python3 studio-cat.py > /tmp/StudioCat.paint
./mobicat-paint 1080 portrait.ppm still oil portrait.csv < /tmp/StudioCat.paint
```

Supply a new CSV filename for each run. The optional motion output uses exclusive creation. For a silent time lapse with FFmpeg, set a playback factor before the score.

```sh
(echo '!0.034'; cat /tmp/StudioCat.paint) | ./mobicat-paint 1080 portrait.ppm video oil movie.csv | \
  ffmpeg -f rawvideo -pixel_format rgb24 -video_size 1080x1080 -framerate 24 -i - \
  -c:v libx264 -crf 16 -pix_fmt yuv420p portrait.mp4
```

- [Memory](Memory.paint) translates one path four times. On a 1000-pixel oil canvas with normal motion, about 24% of the original wet charge remains after the first stroke, 1.9% after the second and less than 0.1% after the fourth.
- [Carry](Carry.paint) pulls cream through red. A fresh cream dip and partial stir produce a pink stroke. Rinsing before the same dip and stir produces a pale control. The location, prior motion and total residual paint differ between passes.
- [Reach](Reach.paint) makes a broad reach and a curl. [Turn](Turn.paint) compares a fast zigzag under direct or actuated control. The loose setting deliberately exaggerates lag.
- [Studio cat](studio-cat.py) assigns the 637 existing paths to a rack of widths. Pigment changes prompt a wipe or rinse. For the final 18 whiskers a 2.5-unit liner is dipped once per three strokes. No planner inspects an image or evaluates the painting.

## Score commands

```text
motor normal
tool filbert 88
dip 103e62 1.8
gesture pull carry 100 88 820
at 0 140 530 0 0 20 0
at 40 440 450 .92 0 24 8
at 100 910 530 0 15 21 3
end
wipe .75
dip fff0bb .6
stir .3
tool off
```

Combine with the [timing syntax](TIMING.md).

| Command | Effect |
|---|---|
| `tool name diameter` | Create or select one of up to 32 brushes. The diameter and fiber count are fixed on first selection. Use a different name for another geometry. |
| `gesture label carry strength diameter ms` | Use the active tool with matching diameter. No automatic loading. The current brush settings control pickup, flex and displacement. |
| `tool off` | Park the tool, retaining its inventory. Return to fresh-brush gestures and legacy paths. |
| `dip RRGGBB dose` | Add 0 to 3 nominal loads. Each bristle accepts wet paint up to three nominal loads. Tips fill before inner stores. |
| `wipe fraction` | Remove a fraction from 0 to 1 of wet paint on each segment. |
| `stir fraction` | Mix toward the wet load's volume-weighted color in K/S space. Zero preserves local variation and one homogenizes it. |
| `rinse` | Remove the wet load and dried residue. |
| `motor off/normal/loose/firm` | Select one response mode, for example `motor loose`. Off resets the arm. Only timed gestures use joint dynamics. |

## What is simulated

The arm solves planar inverse kinematics for the shoulder and elbow after assigning fast transverse corrections to wrist and finger joints. Joint springs have inertia, damping, angular limits and rate limits. A spring at the grip deflects against a drag proxy from recent bristle contact. The resulting coordinates feed the fiber solver. The commanded path uses a blend of linear and quintic timing. The arm travels between marks on a quintic reach with a bounded settling interval. Lifted travel advances the drying clock without depositing paint. The first pose is initialized in place.

The motion CSV records every fourth controller sample plus gesture boundaries. The step counter includes initialization and travel. It excludes explicit waits. The frame column counts emitted video frames. Coordinates use board units. The elbow, wrist, pinch and grip coordinates are the successive link endpoints. The tip includes grip deflection and is the nominal brush target before fiber bending. The wet column reports the current named tool's mobile load before end-of-stroke aging. It is zero for disposable brushes.

Each named brush retains bristle geometry, local pigment films, bend and velocity. Between gestures the solver rotates residual deformation into the new heading and damps it over the elapsed time. Mobile paint dries into an inactive reservoir at service and stroke boundaries. The material audit counts wet and dry stored paint, wiped or rinsed material, legacy discarded loads and canvas film. Run `make test` and `bash test-ui.sh` to check the solver and mock studio.

This is a reduced planar model. One link represents the fingers. Reach, grip and response parameters are illustrative and uncalibrated. The brush is lifted analytically between strokes. Palette operations are instantaneous, and the model has no hand mesh, solvent chemistry or explicit three-dimensional arm musculature.
