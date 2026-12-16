# Painting with the oil studio

Use Linux, Python 3.11+, Make, GCC with OpenMP and FFmpeg with libx264, AAC and ffprobe. Install NumPy, Pillow and SciPy. Allow about 8 GB of scratch disk and 6 GB of available memory per full render. The included lighting plates make Blender optional.

## A new subject

From the repository root, try the small seascape. The first command only plans. The second simulates paint and exports the still, 41.25-second edit and 71.25-second master.

```sh
python -m pip install numpy scipy Pillow
bash rebuild.sh plan --input examples/tide.json --strict
bash rebuild.sh --input examples/tide.json
```

The output folder is `work-tide-wet/`. Use `still` for the 6,000-pixel painting alone. New drawings use the brush-free clean camera sequence. The file prefix Amberlight is retained for compatibility with the existing renderer. The input filename and style select the work directory. Reusing the same name and style replaces previous outputs there. Run one job at a time per folder.

Copy [tide.json](examples/tide.json) under a new name. Supply an ordered list of marks with a part name, tool, six-digit RGB paint, load, pressure and path. Each path needs at least two triples of x, y and full width in quarter millimeters. The canvas runs from 0 to 1000 on both axes, starting at the upper left. Use flat, filbert, round or liner for normal brushwork. An optional second color goes in `other`. For a softener use zero load and action `blend`. Use action `accent` for a deliberate sharp edge. For the ground, designate a part named Ground or set the top-level ground field. Omit that part to begin on bare linen.

Use `styles` to map part names to atmosphere for more shared-edge blending, hard to skip automatic sweeps, or model for the standard treatment. The optional finish object gives the first and final points of interest in normalized top-left coordinates, peak_zoom and end_zoom. See the example. Keep the final framing near a feature that reads on a phone.

## Presets and planning

Both the shell workflow and `studio.painting.plan_oil` default to wet. The planner groups broad pulls before smaller marks within each uninterrupted passage. It removes exact repeated free pulls. Changes of passage, explicit controls, time cues and close-ups preserve order across those boundaries. Use `--preserve-order` to retain all authored marks in their original order. Only the wet preset applies this grouping. Use `--style layered` to choose the previous paint application and original ordering.

The adaptive ceiling counts distinct passages, coarse colors, local colors and brush directions in an 8 by 8 partition. The wet cap is 950. Layered allows 2.5 times the unbounded estimate up to 2,000. Repeated hatching of one color and direction in the same region does not increase the estimated complexity. This is a ceiling, not a target. The planner refuses to truncate an over-budget drawing. Simplify it or use `--budget N` deliberately. Optional sweeps only consume spare capacity. Python callers can pass `report={}` to collect diagnostics.

Before simulation, plan.json records the proposed actions, budget and an 80 by 80 estimate of loaded brush footprints. A warning appears above five mean contacts, above 24 peak contacts, or when more than 6% of the canvas exceeds 12 contacts. These artist-tunable limits are heuristics. They count a swept cell once per loaded stroke, regardless of thickness. Use `--strict` to stop on a warning. The film solver records actual contacts in trace.csv, choices in decisions.csv, fresh and returned volumes in balance.csv and totals in material.json. The still and footage are the final visual check.

## Replaying Amberlight

| Command | Result |
| --- | --- |
| `bash rebuild.sh` | Wet portrait, eight visible brush contacts, two easel edits |
| `bash rebuild.sh clean` | Same painting, two brush-free edits |
| `bash rebuild.sh still --style layered` | Original densely layered drawing and paint settings |
| `bash rebuild.sh robot` | Development overhead view with the hand, capped at 90 seconds |

The portrait's two authored editions pin ceilings of 525 and 1,250 to keep the original sequences reproducible. Custom inputs receive an adaptive ceiling. The portrait scripts use the included color reference to choose pigments. The solver receives the brush paths and pigment controls. It never composites the reference into the painted surface.

Inside `work-amberlight-wet/`, the default reel is Amberlight-First-Light.mp4. The portrait hook features the glint in the iris. The clean cut Amberlight-Clean-Short.mp4 opens on the completed detail. Both retain the 13.75-second closing move. To use macro inserts for a different subject, adapt the featured shot list, pose lenses, contact comparison and opening shot together. The generic JSON workflow deliberately has no hard-coded cat framing. See [the studio](studio/easel/README.md) to regenerate the editable scene and [the physics](PLANNER.md) for solver details.

## Verification

```sh
make test-paint
bash rebuild.sh still
(cd work-amberlight-wet && python test_decisions.py && python test_rollback.py)
bash rebuild.sh still --style layered
(cd work-amberlight-layered && python test_decisions.py)
```

Full easel exports also decode and check both cuts, including the final camera move. The native solver is CPU based. Historical benchmark programs, the interactive brush API and GPU experiments retain their own numerical settings.
