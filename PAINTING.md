# Painting with the oil studio

Use Linux, Python 3.11+, Make, GCC with OpenMP and FFmpeg with libx264, AAC and ffprobe. Install NumPy, Pillow and SciPy. Allow about 8 GB of scratch disk and 6 GB of available memory per full render. The included lighting plates make Blender optional.

## A new subject

From the repository root, try the small seascape. The first command only plans. The second simulates paint and exports the still, vertical reel and its exposure schedule.

```sh
python -m pip install numpy scipy Pillow
bash rebuild.sh plan --input examples/tide.json --strict
bash rebuild.sh --input examples/tide.json
```

The output folder is `work-tide-wet/`. Use `still` for the 6,000-pixel painting alone. Open Studio.mp4 for the default cut. The still retains the Amberlight-6K.jpg name for compatibility. The input filename and style select the work directory. Reusing the same name and style replaces previous outputs there. Run one job at a time per folder.

Copy [tide.json](examples/tide.json) under a new name. Supply an ordered list of marks with a part name, tool, six-digit RGB paint, load, pressure and path. Each path needs at least two triples of x, y and full width in quarter millimeters. The canvas runs from 0 to 1000 on both axes, starting at the upper left. Use flat, filbert, round or liner for normal brushwork. An optional second color goes in `other`. For a softener use zero load and action `blend`. Use action `accent` for a deliberate sharp edge. For the ground, designate a part named Ground or set the top-level ground field. Omit that part to begin on bare linen.

Use `styles` to map part names to atmosphere for more shared-edge blending, hard to skip automatic sweeps, or model for the standard treatment. The optional finish object gives the first and final points of interest in normalized top-left coordinates, peak_zoom and end_zoom. See the example. Keep the final framing near a feature that reads on a phone.

## Reel defaults

Both the bundled study and new drawings use the studio camera automatically. Use `bash rebuild.sh --input examples/tide.json` or request `studio` or `easel` explicitly. The still is square at 6000 × 6000. The 1080 × 1920 edit runs at 24 fps for 41.25 or 60 seconds, including a slow final inspection. Use `clean` for an entirely brush-free film.

Give each feature a descriptive part name and arrange two to four connected marks near each other. The director looks for compact groups, favors distinct parts and checks that at least two loaded strokes actually change the canvas. Softening passes may appear between them. The camera holds the same field over each group, with subtle shifts in angle and light. Each stroke gets about a second. The opening previews a late detail and the remaining passages play chronologically. If no group qualifies, the renderer uses the clean cut. Read features.json for the chosen groups and their frame numbers. Only the camera selection changes. The accepted paint order and material transfer remain the same.

## Presets and planning

All easel presets use the same [per-hair oil solver](PHYSICAL.md). Wet and layered change the planning and the thresholds for softening. The shell workflow preserves authored order, including repeated marks. Python callers using `studio.painting.plan_oil` directly can set `preserve_order=True` for the same behavior. Without that argument, the Python wet planner groups broad pulls first and removes exact repeated free pulls.

The adaptive ceiling counts distinct passages, coarse colors, local colors and brush directions in an 8 by 8 partition. The wet cap is 950. Layered allows 2.5 times the unbounded estimate up to 2,000. Repeated hatching of one color and direction in the same region does not increase the estimated complexity. This is a ceiling, not a target. The planner refuses to truncate an over-budget drawing. Simplify it or use `--budget N` deliberately. Optional sweeps only consume spare capacity. Python callers can pass `report={}` to collect diagnostics.

Before simulation, plan.json records the proposed actions, budget and an 80 by 80 estimate of loaded brush footprints. A warning appears above five mean contacts, above 24 peak contacts, or when more than 6% of the canvas exceeds 12 contacts. These artist-tunable limits are heuristics. They count a swept cell once per loaded stroke, regardless of thickness. Use `--strict` to stop on a warning. The film solver records actual contacts in trace.csv, choices in decisions.csv, fresh and returned volumes in balance.csv and totals in material.json. The still and footage are the final visual check.

## Painting Amberlight

| Command | Result |
| --- | --- |
| `bash rebuild.sh` | Studio.mp4 with automatically framed brush passages |
| `bash rebuild.sh portrait` | Previous eight-shot portrait edit |
| `bash rebuild.sh clean` | Same painting, two brush-free edits |
| `bash rebuild.sh still --style layered` | Densely layered drawing with the same oil solver |
| `bash rebuild.sh robot` | Development overhead view with the hand, capped at 90 seconds |

The portrait's two authored editions pin ceilings of 525 and 1,250 to keep the original sequences reproducible. Custom inputs receive an adaptive ceiling. The portrait scripts use the included color reference to choose pigments. The solver receives the brush paths and pigment controls. It never composites the reference into the painted surface.

Earlier paintings may change when rendered again. To reproduce a pre-upgrade recording, use the revision that made it. For the last 64-strip easel, run the old commands in a separate checkout.

```sh
git worktree add --detach ../mobicat-previous 0419cff1539c51b08379b2259f1623f40291b972
```

Use [the studio guide](studio/easel/README.md) for scene and camera details. The legacy portrait and development modes retain their own filenames.

## Verification

```sh
make test-paint test-physical
python -m studio.sketchbook replay work-current-wet
bash rebuild.sh still
(cd work-amberlight-wet && python test_decisions.py && python test_rollback.py)
bash rebuild.sh still --style layered
(cd work-amberlight-layered && python test_decisions.py)
```

The studio export decodes the complete reel and checks the final camera move. The native solver is CPU based. Historical benchmark programs, the interactive brush API and GPU experiments retain their own numerical settings.

## Selective wet modeling

Use `"technique": "modeled"` at the top level of a new drawing. Older drawings keep the previous wet planner. The layered edition uses its own planner. A complete square sample is in `examples/orchard.json`.

```sh
bash rebuild.sh plan --input examples/orchard.json --strict
MOBICAT_CROSSFLOW=1 bash rebuild.sh --input examples/orchard.json --strict
```

Paint the shadow, midtone and light masses first. Indicate a half-tone on one side of a normal loaded stroke using `"halftone": "b48a67"`. This replaces the second brush color. Use smaller sweeps to turn the form and reserve your strongest accents for the end.

Assign `edge` on a mark, or set the passage name to one of these values in `styles`.

| Edge | Treatment |
|---|---|
| hard | Wiped detail brush, low exchange, protected footprint |
| soft | Loaded filbert or chosen tool with pickup and optional crossing |
| lost | Lighter charge, stronger softening target and optional reversed sweep |
| broken | Interrupted bundle delivery, no automatic return stroke |

Explicit tool controls such as brush ID, wipe and action take precedence over the automatic charge. Put the edge label on ordinary marks without those controls for automatic handling. Very narrow untagged marks and close-ups default to hard. Repeated bright curves within one passage lose emphasis after two similar arcs. The planner compares normalized shapes and records the affected origins in plan.json. It never substitutes a source image.

At the end of each passage the planner proposes oblique crossings where it can avoid previously protected marks. The optional budget is capped at 39% of the authored count and bounded by the total budget. Each pass uses the current surface after preceding contacts. The CPU solver measures contrast across the original local gradient at spans of 0.5 and 1.5 mm. It tries three contact settings and discards an ineffective sweep or a large local brightness shift. It checks the reverse trip as a separate contact so that a second traversal can pick up paint left by the first. A return path can still succeed if the forward trip was declined. Check decisions.csv for accepted and rejected passes. Hard-edge protection is a coarse geometric test. A human should check focal details at final viewing size.

The optional MOBICAT_CROSSFLOW=1 switch exchanges pigment and age between neighboring wet bristles roughly every millimeter of travel. It leaves volumes unchanged, skips stains, combs and low-exchange accents, and never blends the finished image. It operates on the studio CPU solver. Omit the switch for independent bristles. The coefficients are experimental and have not been calibrated to physical oils.

To check the transfer behavior, run `python session/test_seams.py work-orchard-wet/surface` from the repository root. This uses disposable swatches under both physics settings.

## Game backgrounds

For a live game background, build the standard studio reel first and run `bash ../studio/field/build.sh` in its work folder. See the [live capture guide](studio/field/README.md) for the silent overlay, camera movement and OBS setup.

## Atelier mode, milestones 16–18

For a new custom wet study, pass `--atelier` to `rebuild.sh`. This enables the modeled planner and bristle crossflow. Omit the flag to use direct paint loads. The Polymorph example uses the same authored sketch as the earlier Orchard study. It does not require an icon to paint.

```sh
bash rebuild.sh --input examples/orchard.json --strict --atelier
cd work-orchard-wet
python check_atelier.py
python ../studio/easel/compare_reel.py /path/to/your/reference.png Comparison.mp4
```

Use a new input basename to keep an existing work folder intact. The optional final command appends five seconds to the studio video, with the finished simulation above the supplied reference. It writes a silent vertical movie and checks the decoded output against the 90-second ceiling.

### 16. Finite mixtures

The seven tube colors in session/atelier.py are spectral approximations. Each tube starts with 37 mL. A constrained fit produces nonnegative volume fractions that sum to one. A mixture on the palette has two sides. The brush picks up different amounts from each according to lane position and initial roll. Similar mixtures can be revisited. The planner estimates a reserve from up to three upcoming compatible marks on the same brush. The live solver checks what is still available, transfers excess to neighboring dry bundles and spends the charge as it advances.

The palette stock, carried fresh paint, wipes and delivered material balance independently of the existing canvas pickup and redeposition audit. In atelier.csv, dip_ul leaves the palette, discard_ul goes to the rag and delivered_ul reaches the canvas. A loaded mark may use zero dip volume. The animated glass uses these dip events and reconstructed colors. Its visible grooves and knife trajectories are illustrative. It does not solve the 3D shape of each palette mixture.

### 17. Local observation

Before binning a loaded path, sample 21 stations on its center and on both sides. The live film and intended tone guide a small lateral correction of at most 6.8 percent of local width. Modeling strokes can lighten their delivery, scumble through the tooth or abstain on a resolved patch. The existing transactional softening pass still evaluates three contact settings with rollback. This is local control inside an authored composition. It does not generate a new drawing or infer anatomy. The icon is only read by the comparison command.

### 18. Gesture and replay

Roll, lean and pressure interpolate through three controls at landing, midstroke and release. Roll redistributes contact across the ferrule, changes effective width and alters the pressure of individual guide rods. The macro renderer uses the resulting tip traces, mixture colors and recorded corrections. Studio mode captures up to seven multi-stroke passages with crop sizes based on the lens. The solver keeps one reservoir per hair and uses approximate material constants.

Use `make test-paint` for the unit suite. The session-specific check verifies every dip, retained volume and delivered amount against the material and decision ledgers. See the solver log for the separate nine-band and volume residuals.
