# Wet-on-wet transfer in Mobicat Paint

The film solver in this project runs on the CPU. It inherits the original guide rods and contact field. Changes apply to the film pipeline built by session/setup.py. Other standalone or GPU solvers are unchanged.

## What happens when the brush crosses wet paint

Every simulated hair has its own paint reservoir. At each contact sample the dominant rod exchanges paint with the canvas in travel steps of at most 0.25 mm. The hair can return its existing load before picking up new paint. The knife and cloth use 64 strips. See [physical oil](../PHYSICAL.md) for release, flow and the material ledger.

The material record includes volume, mixing time and nine spectral absorption-to-scattering ratios (K/S). Constant scattering is assumed when mixing linear K/S by volume. RGB input uses the existing spectral approximation. The canvas has an exposed mobile layer over an optical backing. Fresh coverage can bury part of the older layer. The solver accounts for that buried material separately. Global pressure flow, the local six-slab pass and the capillary pass exchange material in the exposed layer. Optics are recalculated from pigment, depth and backing after transfer.

The solver checks total volume and each volume-weighted K/S inventory against delivered fresh paint at the end of the run. It includes remaining brush loads, the wipe sink, mobile film and buried paint. These checks test numerical consistency. They cannot validate a real pigment recipe.

## Brush controls

To use these controls, add fields to the stroke dictionaries before score.py runs. Each film run starts with clean tools. A brush is keyed by tool type and optional brush ID. Returning to that brush restores its held paint.

| Field | Meaning |
| --- | --- |
| load | Fresh paint delivery setting from the original scoring system. Zero admits no new pigment. |
| brush | Optional ID within a tool type, default 0. Use separate IDs for dedicated light and dark brushes. |
| wipe | Fraction of held paint removed before the pass. 0 retains the load, 0.5 removes half and 1 clears it. If omitted, the compatibility rule is min(1, load / 48). |
| supply_ul | Optional upper bound in microliters on the fresh dose. The solver allocates that dose by reservoir demand and spends it in travel order. Excess supply stays off the brush. |
| pressure | Contact pressure multiplier inherited from the original score. |
| speed | Travel speed in mm/s, default 128. |
| body | Positive flow resistance setting, default 0.60. |
| wait_s | Additional seconds before starting the stroke. Default 0. The simulated clock includes transit and 0.183 s between passes. |
| exchange | Wet pickup and interfacial mixing multiplier, default 1, range 0–2. Existing brush contents can still return when exchange is 0. |

For example, the following pass uses a wiped filbert to soften an already painted boundary. Keep the paint field for the score format even on an unloaded stroke. Change wipe to 0 on subsequent passes to retain lifted paint. To place a clean accent, set wipe to 1 and give the brush a fresh load.

```json
{"tool":"filbert","brush":"softener","paint":"e2d5bc","other":null,"path":[[417,440,48],[586,440,48]],"pressure":0.84,"speed":72,"wipe":1,"load":0,"close":false}
```

## Historical measurements

The table records the earlier 64-strip transfer pass. The current comparison script exercises the per-hair solver and can give different results.

Run `bash session/compare.sh` from the project root. This builds the original transfer pass and its replacement, then runs both with identical input paths. It also renders the comparison sheet and runs test_wet.py. The comparison uses temporary working directories for the painting data. The script writes executables, generated C++ source and swatches in work-comparison. Avoid running another build in that same directory concurrently.

The test changes only the starting pigment from red to blue. The same filbert travels into a tan patch. Each pass begins with a wiped brush. The first nine small strokes away from the test area activate the same bristle texture as the rest of the film. The test finds the last column affected by the starting pigment before crossing. It samples a 10 × 6 mm strip beginning 1 mm beyond that column. The mean channel difference uses absolute differences in displayed 8-bit RGB.

| Fresh setting | Original changed pixels | New changed pixels | New mean difference at 1–2 mm | At 11–12 mm |
| --- | ---: | ---: | ---: | ---: |
| 0 | 0 / 3,840 | 3,840 / 3,840 | 34.52 | 13.92 |
| 12 | 0 / 3,840 | 3,840 / 3,840 | 56.66 | 22.83 |
| 46 | 0 / 3,840 | 3,840 / 3,840 | 12.54 | 4.18 |

The light ivory load shows the greatest displayed difference in this specific comparison. Fresh paint changes both reflectance and coverage. A changed pixel indicates sensitivity to upstream color. It gives no direct measurement of mixing fraction. The test also verifies a fading tail beyond the sampled strip, a separate brush, a full wipe, a half wipe, supply limits and one versus five thread reproducibility.

See balance.csv and log in a completed work directory for this portrait. In trace.csv, laid_ul includes redeposition. The palette uses only fresh_ul from balance.csv when available.

## Limits

The reference portrait suggested trying selective softening and clean accents. The footage cannot establish viscosity, wet time or the painter’s amount of premixing. The default four-hour exponential mobility time and transfer coefficients are modeling choices. They have not been fitted to physical swatches. The swept-contact model resolves a single closest path phase per cell, so split a self-crossing path into separate passes. The backing cannot be excavated once buried. The palette illustrates fresh paint use. See [the planner guide](../PLANNER.md) for active wet passes and their acceptance criteria.
