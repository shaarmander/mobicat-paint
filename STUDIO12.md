# Three oil studies

The new studio takes a planned gesture through a compliant robot grip, packed brush, wet canvas and visual feedback loop. Each study begins on bare linen. The source of each composition is a short program in [exhibit.py](studio/exhibit.py). There is no photograph, hidden raster target or image tracing step.

## Reproduce the studies

Use Linux, Git, Make, a C++17 compiler with OpenMP, Python 3.11+, Node with npm, FFmpeg with libx264 and AAC, DejaVu fonts and Chromium with WebGL 2. Install the following dependencies from the project root.

```sh
python3 -m pip install -r requirements-studio.txt
npm install --prefix studio
python3 -m playwright install chromium
make test-studio12
make studio12-film
```

Use `make studio12-art` to skip the WebGL and encoding steps. To film an existing set of paintings run `python3 -m studio.cinema build/studio12`. Set `MOBICAT_CHROME` to use another Chromium executable. The three HTML files contain the renderer, its license and replay data. Open one in a WebGL 2 browser. Restart begins at the stand. Grip follows the fingers. Clock uses the individual flight and stroke durations. The other speeds compress each complete gesture into a fixed interval. The bar scrubs by gesture, including travel in its first 24 percent.

### Observed CPU results

| Study | Marks | Local decisions | Chose to stop | Oil on linen | Wall time |
| --- | ---: | ---: | ---: | ---: | ---: |
| Nocturne | 509 | 6 | 1 | 9.677 mL | 54.9 s |
| Citrus | 529 | 10 | 5 | 13.486 mL | 75.8 s |
| After Rain | 790 | 18 | 13 | 11.276 mL | 92.6 s |

These are individual runs on a shared CPU with variable contention. They include four small composition trials, physical stroke planning, oil simulation, replay crop creation and writing the 1,800 px square PNG. Initial practice, browser capture and video encoding are separate. The canvas represents a 250 mm square. The cell pitch is 139 µm. The interactive recording uses 1,080 px square textures and compressed crops. The phone films alternate accelerated passes with five tracked close-ups. They use a synthesized soundtrack, 24 frames per second, H.264 and AAC. The PNG is the highest-resolution output.

## 9 · Packed contact and local oil flow

| Board solver | Work per brush | Intended use |
| --- | --- | --- |
| guide | 64 guides, three permanent oil layers | Milestone 8 compatibility, thumbnail plans |
| dense | Each manufactured hair, adaptive segment sampling, two contact sweeps and temporary volume tiles | Default for the three studies |
| fine | Same hairs with all 24 interval samples in each candidate pair | Comparison and convergence checks |

The default constructor still selects guide for older clients. The new examples request dense explicitly. The four CSV files are simulated ferrule sections from the original [paired brush tests](STUDIO8.md). Regenerate them with `python3 -m studio.ferrules build/studio8/adaptive` after a native audit. The liner has 19 hairs, the round 276, the filbert 1,260 and the flat 1,616. A fan uses a spaced loading pattern on the flat. The knife and cloth use separate transfer laws.

Each hair has a measured-in-simulation taper, diameter and length. One bending mode carries lateral displacement and lag along the stroke. Film height and wetness affect its slip. Eight nearest ferrule neighbours form a fixed candidate list. Two Jacobi passes project transverse errors using the same tapered-link distance routine as the native solver. The footprint integrates the solved tips into 192 transverse samples. Only 64 summaries are kept for replay, where 150 display filaments approximate the visible bundle. Requested widths can stretch a manufactured footprint for broad blocking strokes. The model is a reduction of the full shaft dynamics. It can miss new neighbours, and the earlier submicron contact results do not apply to this reduction.

Two staggered grids of 8 × 8 × 6 finite-volume tiles refine exposed, loaded paint. Independent voxel fills and nine pigment channels move through horizontal faces, squeeze upward and drain into unsupported space. The solver collapses each tile into its surface layer, preserving the pre-existing two lower layers. Keeping the lower layers separate prevents artificial darkening of light overpainting. This local solver approximates flow during contact. It does not integrate a persistent free surface between strokes.

A separate precision route runs the original 24-link, adaptive particle solver on a single loaded gesture. It transfers the settled oil volume to the board without re-depositing or spending it twice.

```python
from studio.oil import Board, Mark
from studio.reference import place

mark = Mark([(482,500,1),(491,499,1.5),(501,497,1.5),(517,504,1)], "a0252f",
            "liner", 52, .68, speed=48)
with Board(1024, solver="dense") as board:
    hit = place(board, mark)
    print(hit.ink, board.ledger())
```

The reference route uses clean primed linen during its solve. Existing wet studio paint can receive the deposit but does not feed back into that native solve. It is for single-pigment accents. The three full paintings use the faster adaptive footprint and volumetric tiles throughout.

### RTX 5080

```sh
make test-studio12-cuda
MOBICAT_BACKEND=cuda python3 -m studio.salon build/studio12-gpu --side 1800 --movie 1080
```

The shared kernels compiled to sm_120 using NVRTC 12.8. Set NVRTC_LIBRARY to the NVRTC shared library if needed. The device test needs the NVIDIA driver and nvidia-smi. It reports physical device and driver, per-tool wall times after warm-up, total film balance and maximum errors versus CPU for guide, dense and fine. On the production path the guides, packed contact buffers, projection, binning, deposition, voxel grid and optics stay on device through the stroke. Root tables and path keys upload per stroke. Python reads contact histories and film crops. The separate native solver retains its CPU stages. No GPU was present during development of these studies. Device execution, numerical parity and throughput require hardware validation.

## 10 · Robot motion

[Arm](studio/arm.py) steps three torque-limited flexors and a wrist with inertia, damping and angular stops at intervals up to 2 ms. Pad springs produce a friction limit. Insufficient grip changes stroke width, pressure and position, and the controller resets excessive slip before the next action. The replay records normal force, axial slip, wrist angles and three pad forces. The remaining hand articulates through inverse kinematics. Flight paths use quintic interpolation and explicit station contacts. The rack and palette are scripted stations. There is no general arm collision solver. The six visible wells indicate colour families. The inventory supplies requested mixtures and accounts for pickup, wiping and waste separately.

## 11 · Oils

The earth, white, blue, lake and black recipes control binder fraction, yield, body, skin time and scattering. Surface skin and slower bulk cure reduce pickup. Adjacent columns exchange mobile binder. The models are illustrative and share one set of mechanical properties per column. There is no molecular diffusion or fully separate liquid-oil phase.

Use `studio.medium.use(mark, "lake", "glaze")`, or select body, scumble or impasto. `studio.medium.relight(board, age_h=48)` renders a hypothetical aged surface using a dielectric GGX highlight and Smith masking without changing the simulation. `board.wait(seconds)` advances its clock. Curing is evaluated lazily at contact. The standard films retain the original lighting for comparison.

For a measured opaque paint sample supply a two-column CSV of increasing wavelength in nm and reflectance fraction in (0,1], covering 420–660 nm. Pass `studio.medium.reflectance(path)` as the paint field of Mark. This estimates K/S using the opaque-limit assumption. It cannot identify K and S separately. The three examples use approximate spectra from authored colours. The recipes have not been calibrated to physical tubes.

## 12 · Agent control

```python
from studio.exhibit import PALETTES
from studio.oil import Board, Mark
from studio.painter import Painter, train
from studio.medium import use, relight

with Board(768, solver="dense") as board:
    artist = Painter(board, train(), PALETTES["Citrus"].split())
    base = Mark([(122,680,12),(490,480,112),(813,415,35)], "225585")
    artist.apply(use(base, "blue", "body"))
    for test in artist.suggest((80,300,880,780), "ffc86b", focus=(500,490)):
        artist.consider(test, "light", .76)
    image, height, ledger = artist.observe()
    image.save("gesture.png")
    relight(board, age_h=24).save("one-day.png")
    artist.save("Notebook.json")
```

The agent decides the composition, palette, marks and visual objective. The optional suggest method follows boundaries of the current canvas and avoids excessive buildup. It returns editable paths. The three supplied studies rank four thumbnail placements by contrast, balance and border crowding. They use authored paths, with alternatives at selected highlights. Each local decision compares three trial strokes with leaving the paint in place. Only the winning action spends paint and updates the arm. Rejected trials restore the full region. The journal includes losses, observed scores, material balance and practice data. The painter learns effective width from 18 practice marks and suitable deposited strokes. Use `--memory build/studio12/Notebook.json` on another run to carry this calibration forward. This is bounded visual feedback, with the subject, style and main gestures supplied by the author.
