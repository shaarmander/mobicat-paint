# An oil painter with feedback · Milestone 4

Two original studies share a notebook. In *Low Tide*, a round brush finds a way to put a thin warm reflection over wet blue water. A second session, *Amber Hour*, tries that setting on a fold of fabric near a sleeping cat. It also compares eyelid shapes, revisits an edge, and paints a shoulder glaze.

The artist supplies the composition, paths, order, artistic judgments and review windows. I wrote the demonstrations in stages while inspecting the actual oil. Running the scripts again replays those authored decisions and evaluates the alternatives against the current material. There is no photograph, target painting, fitted mask or generated texture in the loop. These are examples for a human or an agent using the Python interface. The desktop studio and original MCP server retain their existing tools.

| Stage | Capability | Entry point |
| --- | --- | --- |
| 4A | Measure nine brushes on dry, wet and ridged grounds | [Practice book](PRACTICE.md) |
| 4B | Plan from a path and three widths, compensate for drift and short endpoints | [Motion planner](practice/plan.py) |
| 4C | Observe RGB, relief and wet thickness. Simulate alternative gestures in isolation | [Easel](atelier/easel.py) and [native session](atelier/session.h) |
| 4D | Compare local color, edges, value and detail. Preserve the current state when changes miss the goal | [Artist](atelier/director.py) and [measurements](atelier/vision.py) |
| 4E | Store and recall successful flow settings with provenance, trial scores and crops | [Notebook](atelier/experience.py) and [transfer experiment](atelier/transfer.py) |

## Run the two paintings

Use Linux with Git, GNU Make, g++ with OpenMP, Python 3.10+, NumPy and Pillow. The optional video uses FFmpeg with libx264, SciPy and DejaVu fonts. Allow about 3 GB of working space. Run from the project root with a fresh output directory.

```sh
make practice
make test-practice test-atelier
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=4
python3 -m atelier.study paintings/session
python3 -m atelier.transfer paintings/session
python3 -m atelier.report paintings/session paintings/Studio-Record.zip
python3 -m atelier.film paintings/session paintings/exports
python3 -m atelier.macro paintings/session
python3 -m atelier.movie paintings/session paintings/exports
```

The first command after the export paints both boards. The second runs six additional tests with the notebook frozen. The report command makes an offline archive. Extract it and open `index.html` to compare the trial crops. The last three commands are optional. They render 3D views, record close-ups at a higher camera sampling rate and produce the phone and full size edits with synthesized audio. Camera tracks, close-ups and captions in this demonstration are specific to the two scores.

- Each session writes `oil.paint` with committed gestures, `oil.scene` with 3D frames, `audit.log`, and `journal.jsonl`. Trial commands never enter the main animation.
- Review the `view-*.png` files and their grayscale thumbnails. Trial folders contain unlit crops of the actual alternatives. The lit still exports are 1440 square. The native viewing windows are 672 square for the sea and 1024 square for the cat, at 62.5 µm spacing on the simulated surface.
- The notebook is a local SQLite file. The `lessons` folder contains a portable JSON report and paired PNGs. Use a different notebook path to start with no experience.
- `transfer/report.json` contains the six matched comparisons. The logs include misses, rejected alternatives and cases where the artist kept the existing painting.

## Use it in a new painting

Keep an Easel open while looking at checkpoints. Coordinates and requested widths here use board units of 0.25 mm. A crop takes left, top, right and bottom coordinates. The artist can choose a new action after any checkpoint.

```python
from atelier.easel import Easel
from atelier.experience import Notebook
from atelier.director import Artist, Goal

with Easel("paintings/evening", side=96, ground="143a56") as s:
    a = Artist(s, Notebook(s.folder.parent / "session" / "memory.db"), "Evening")
    s.apply(s.mark("265d82", 18, 5, 46, 48, 49, 91, 45, tool="soft"))
    water = s.checkpoint("Water", regions={"under": (38, 45, 66, 50)})
    choice = a.choose(
        Goal("reflected light", (38, 45, 66, 50), .32, 11, "Retain the blue"),
        "ffebbc", 4, 23, 47, 50, 48, 77, 46, flows=(100, 20, 8, 0)
    )
    print(choice["source"], choice["chosen"])
    s.checkpoint("Evening")
```

The example uses the previous study directory. A new notebook in an existing parent directory works too. See [the coastal study](atelier/tide.py) and [the portrait](atelier/amber.py) for full sessions.

### What the controller can decide

- A live look returns unlit RGB plus two depth channels quantized to 0.1 µm. Reading a live view creates a brush-free presentation frame and leaves simulated time unchanged. A preview runs in a copy-on-write child of the single-threaded native painter. Brush loading, elapsed simulation time, canvas deformation, wet paint and particle history all start from the same state. The preview exits after writing on a second pipe. A committed choice must match the preview in RGB, both depth channels, stroke count, time, packet count, deposition and pickup.
- The 4B motion planner uses dry swatches by default as an initial estimate. Supply a surface explicitly when useful. Live trials always run on the existing canvas. Flow is the transfer percentage in the native gesture command. The pigment load is a separate control.
- `choose` projects RGB movement onto the intended color direction, with a denominator floor equivalent to 40 RGB levels. It takes the 80th percentile inside the artist's window. This is a descriptive fractional response and can exceed one for an overshoot. The cost adds a soft penalty of 0.15 times the fractional excess above a specified 90th-percentile oil height increase. Include flow zero to allow leaving the area alone.
- `edit` compares alternative gestures or groups. Supply a nonnegative loss and a minimum improvement. A tie favors keeping the current painting. A zero loss can stop before any previews. In the portrait, the eyelid comparison measured contrast in two small rectangles. A second test examined its outer corner. Local contrast can reward a line that looks too heavy.
- The notebook stores a flow setting when the nonzero winner scores below 0.18. It filters by engine fingerprint, task, tool and wet versus set paint. A distance over value, wet thickness, requested color movement, width, pressure and pigment brightness rejects distant examples. The closest match becomes the first candidate. With no match and no supplied flows the fallback is full flow. Use `learn=False` to freeze the book and `recall=False` for an independent control. This is local retrieval. No neural training happens.

## Reference results

| Check | Observed result |
| --- | --- |
| Width control across 16 paired marks | Mean absolute width error fell from 0.752 to 0.204 mm. Fifteen marks improved. |
| Water reflection | Five trials. At 5% flow, added relief was 3.9 µm. At full flow it was 72.2 µm. |
| Fabric fold in a second process | Absolute error for a requested 0.320 color change was 0.045 with the recalled setting and 0.434 at full flow. |
| Six more wet passages | Mean absolute response error was 0.054 with recall and 0.488 at full flow. All six favored recall. |
| Eyelid | Deep violet minimized center contrast error. Three later attempts to taper the outside failed the local test. |
| Shoulder | One glaze reduced the local value difference from 0.421 to 0.267. |
| Reproduction | The two runs matched all 12 unlit checkpoints. The 210-stroke cat produced an identical spatial stream. |

One repeat took approximately 40 seconds for the 112-stroke sea and 87 seconds for the 210-stroke portrait on a shared CPU, excluding rendering. The simulation clocks advanced 30.1 and 62.3 seconds respectively. Solver mass residuals were below 3 × 10⁻⁸ relative on both. These results describe this build and these particular motions. The six extra cases all use one round brush, comparable wet grounds and a single goal. They test one transferable setting against full flow. They do not measure general painting ability or real-world oil accuracy.
