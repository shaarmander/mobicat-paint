# Sunbeam

This branch connects a packed-bristle experiment to a faster oil studio. The two renderers have different jobs. The packed brush resolves 24 segments per hair, reports residual overlap at the moment of transfer and runs the local 3D oil model. For a whole painting the studio learns how the packed brushes load across their width and uses 64 guide samples per stroke. Its cost scales with the affected surface area.

## Make the paintings

Use a Linux C++17 compiler with OpenMP, Make, Git and Python 3.11 or newer. The film also needs FFmpeg with libx264 and AAC, Node.js with npm, a Chromium build with WebGL 2 and DejaVu fonts. The CPU path works without CUDA.

```sh
python3 -m pip install -r requirements-studio.txt
make test-studio8
make studio8-art
```

The first painting is a 2,048 × 2,048 px study of a sleeping cat on a 25 cm square. The second is a 1,536 px seascape composed from a vocabulary of marks. The output directory defaults to `build/studio8/study`. Its two paintings, wet-film balance, practice data, trial decisions, learned liner setting and ranked plans are independent of the browser. No image files serve as painting targets.

## Move around the studio

```sh
npm install --prefix studio
python3 -m playwright install chromium
make studio8-viewer
make studio8-film
```

Open `build/studio8/Sunbeam.html` in a WebGL 2 browser. All assets and the Three.js license are embedded. Select Play to start at the palette. Drag to orbit, pinch or scroll to zoom and scrub to review an individual mark. Select **Grip** for a close-up that follows the hand. From the finished painting this opens the whisker passage. Press Play for slow motion, orbit to see the finger pads, or scrub back to the palette. View restores the wide camera. Relief switches between the simulated height and 7× vertical exaggeration with a lower light angle. The canvas replay is 1,040 px square. Use the PNG to see the painting at full resolution.

The capture script uses software WebGL. Set `MOBICAT_CHROME` to an existing executable if needed. The movie combines a separate native filbert close-up, the studio orbit, accelerated passages with the hand hidden and a final still. It writes full-size and phone-compatible H.264 files with a synthesized soundtrack, plus a short hand study in `Robot-Grip.mp4`. For a fresh film after a change to the art or renderer use a new output directory, for example `make studio8-film STUDIO_DIR=build/studio8/take2`. Captured JPEG frames in an existing directory are reused.

## 5.2 · Test the brush before and after paint transfer

```sh
make test-tuft test-coupling
OMP_NUM_THREADS=5 make studio8-audit
```

This is a long CPU run. It captures eight spatial scenes, compares the exact text of each gesture, checks handle poses, hair roots and radii, and independently scans the saved segments. For an existing set of paired scenes run `python3 -m studio.audit build/studio8 build/studio8/Studio-audit.json`. To refit the four loading curves from the first twelve loaded frames, run `python3 -m studio.calibrate build/studio8/adaptive` and rerender the art.

The packed solver remains selectable. `MOBICAT_COUPLING=on` runs the 5.1 baseline. The new mode is `MOBICAT_COUPLING=adaptive`. Set `MOBICAT_AUDIT_CONTACTS=1` to measure both stages. Each segment can track one preferred wet neighbor with a capture and release gap, contact age, static friction and sliding friction. Large residuals activate more substeps on the next ticks. Local projections revisit the unresolved neighborhood. Additional broad sweeps redistribute large residuals through the shaft before repeating the local check. The underlying swept force kernel uses bounded conservative advancement on fast pairs. Projection is iterative, with a finite budget. No continuous nonintersection guarantee is claimed.

Use the peaks at transfer and after transport for the measured residuals. The force prediction is taken earlier. A low final peak can hide a poor transfer. A recorded frame also samples only part of the simulation. The audit expresses residual depths in µm and compares the four scripted loads against a 1 µm goal. This is a numerical tolerance study. No optical measurements of actual brushes were made.

### CPU reference results

All four paired strokes met the 1 µm criterion at both stages. Each row compares the same scripted gesture and packing. The adaptive flat needed 153 additional substeps and 153 restarts of the wider constraint sweep. The earlier five-wave variant peaked at 49.13 µm during transfer, even though it reached 0.823 µm after transport.

| Brush | Hairs | 5.1 at transfer (µm) | Adaptive at transfer (µm) | Adaptive after oil (µm) | Checks per stage |
| --- | ---: | ---: | ---: | ---: | ---: |
| Liner | 19 | 0.721 | 0.468 | 0.353 | 186 |
| Round | 276 | 0.840 | 0.579 | 0.518 | 231 |
| Filbert | 1,260 | 6.784 | 0.823 | 0.720 | 176 |
| Flat | 1,616 | 109.385 | 0.825 | 0.824 | 404 |

The separate geometry scan found a maximum of 0.817 µm across 4,654,080 saved flat link samples. The quarter-second flat gesture took 1,232 s on a shared CPU with five OpenMP threads, including the two live checks and scene capture. The studio painting run took 57 s on the same shared machine for 713 strokes, including trials and recording its compact replay. This excludes the packed calibration experiments and video rendering. The two timings describe different workloads.

## 5.3 · GPU work

```sh
make studio8-cuda
make test-studio8-cuda
make test-tuft-cuda
MOBICAT_BACKEND=cuda make studio8-art
```

NVRTC 12.8 or newer compiles the CPU-shared functions to sm_120. Set `NVRTC_LIBRARY` to the NVRTC shared library if needed. CUDA execution requires the NVIDIA Linux driver and a compatible device. Selecting CUDA fails explicitly on an unavailable device. The CPU is the default. The driver tests compare packed link and rod results and compare guide motion, layer heights and output color on a pair of interleaved studio contexts.

The packed CUDA path handles force gathering and angular bending along each rod. It transfers state each step. Ordered pair corrections, packing, support contact, surface tracking and localized free-surface flow remain CPU work. The studio CUDA path keeps the film resident and dispatches guide prediction, constraint projection, path binning, deposition, four conservative face passes and optics. Python receives stroke regions and guide histories. Trial rollback copies the region being tested. Real-device validation and profiling are outstanding.

## 6 · What is in the paint

The studio uses three finite-volume layers per cell. It removes oil from the top down, pushes previous deposits into deeper layers, and transports pigment with the transferred volume. Yield stress, a shear-thinning law and structural breakdown and rebuilding control mobility. The knife leaves a thicker lip. Cloth lifts paint. Studio columns approximate displacement through depth. The separate packed path retains capillary bridges and the particle-based local 3D solver used in the filmed filbert test.

The studio stores nine K/S values between 420 and 660 nm. Finite-thickness Kubelka–Munk reflectance is evaluated from the canvas upward. Supply a nine-element array or nine absorption/scattering pairs to `Mark` for your own material. Hex colors are converted to approximate spectra. The model assumes common scattering strength and uses a simple display transform. Tube paint measurements and a colorimetric calibration remain future work.

The slow wet bend uses a saturating approximation scaled to the midpoint of the approximate residual range in [Gülzow et al., Appendix A](https://doi.org/10.3390/app10103396). The saturation length and time constants are model choices. The fitted gain applies to a wet-nylon example. Extending it to other brush types is an approximation.

## 7 · Planning and feedback

`Artist` accepts supplied gestures, a visual loss, a region and alternatives. It learns tool-specific width corrections from 48 practice swatches. Twelve other swatches check the prediction. It preserves a no-action candidate, restores all trial cells, and verifies the selected result after committing. Scores can use color and depth. Rejected trials consume no inventory.

```python
from studio.artist import Artist, PaintBox
from studio.oil import Board, Mark

with Board(768) as board:
    artist = Artist(board, supply=PaintBox(500))
    mark = Mark([(110, 530, 3), (460, 310, 45), (831, 450, 6)], "d56b32")
    artist.apply(mark)
    artist.choose("accent", [mark.scale(.4), mark.scale(.7)],
                  lambda rgb, h: abs(h.mean() - 24), (390, 280, 520, 365))
    board.image().save("study.png")
```

Sunbeam builds on the 637 authored gestures in `Drowsy.paint`, adds reflected light and fur accents, and compares three variants plus the current painting at each eye and the nose. The agent controls these local decisions. It saves its liner setting to `Honey.json`. Last Light uses that setting and ranks twelve thumbnail paintings for contrast, balance, separation and cool color. The horizon, placement, palette, tool and layer order vary. The motifs and scoring objectives are authored. This is a bounded composition exercise.

## 8 · Tools and replay

The palette experiment transfers finite doses through a knife, a two-color wet patch, a filbert and a wiping cloth. The recovered tint supplies a cheek accent. The portrait uses a separate 15 mL stock with on-demand colors, returns compatible pickup, and books the rest to cleaning waste. Stock, film, residue and waste are reported independently. A tool switch or a recorded cleaning transfer need not have a separate animated shot.

Playback stores post-stroke crops and cell arrival phases along with heights, paths and 64 guide histories. The studio robot has a graphite frame, white segmented shells, split palm, wrist bearing and 15 articulated finger segments. A three-point grip seats the thumb, index and middle fingertips on the tapered handle. A two-link reach calculation keeps the remaining joints connected as pressure changes. The ring and little fingers fold with the outer palm. The renderer positions the forearm independently of the brush roll. The 150 fine display filaments interpolate the guide samples. The hand is kinematic and the viewer reconstructs motion between samples. Height is quantized to 1.5 µm before WebP compression and the optional magnification affects display only. Inspect uncompressed volume values in the audit.

Run `npm test --prefix studio` after installing the viewer dependencies. The test samples seven tools, 41 pressure settings and three lift heights. It checks link lengths, the three contact points, fingertip spacing and centerline clearance around the shaft. It treats the fingertips as round pads and allows up to 0.07 mm of pad compression. It does not simulate actuator forces or test collisions between detailed meshes.
