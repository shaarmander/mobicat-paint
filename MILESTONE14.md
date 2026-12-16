# Oil in motion

This is the Milestone 14 development build. Use it for native-pitch contact studies and experiments in selective refinement. The 35.5 s film shows five material tests, a lantern brush stroke, a controlled comparison and the full composition.

## Build and test

On Linux use GCC with OpenMP, Make, Python 3.11+, FFmpeg with libx264 and AAC, and DejaVu Sans or the optional fonts below. Run from the project root.

```sh
python -m pip install numpy scipy Pillow
make -j2 studio14 tuft-paint
export OMP_NUM_THREADS=4 OPENBLAS_NUM_THREADS=1
python -m unittest studio.test_studio14 studio.test_coupled studio.test_studio studio.test_salon studio.test_linen
python -m studio.device14 --cpu
```

## 14A · A 250 mm square sheet

A 25 µm grid has 100 million cells. The 44 floats per cell would occupy 17.6 GB before allocating working buffers. Sheet pages 64 × 64 blocks through one window, persists cold state with lossless compression, and commits a whole gesture in one SQLite transaction. A moving stroke carries its brush load, liquid bridges and joint states over page boundaries. Only the first and last segments add approach and lift. Weave comes from world coordinates. The window has to cover the entire local tool footprint. Increase it for larger brushes.

```python
from studio.sheet import Sheet
from studio.oil import Mark

m = Mark([(472,500,10),(528,500,10)], "fe8414", "round",
         pressure=1.1, speed=64, load=80)
with Sheet("test.db", window=448) as paper:
    print(paper.mark(m, trial=True))
    print(paper.mark(m))
    paper.export_png("detail.png", (4600,4800,800,400))
    paper.export_png("sheet.png")
```

Use a new filename for a clean test. Path keys are x, y and width in quarter millimetres. Export boxes use pixel coordinates from the top left. See [the units guide](MILESTONE13.md) for the other controls. A fresh load is the default. Use reload=False for retained pigment. On the test host a 14 mm stroke crossed four windows with a peak process footprint near 123 MiB including Python. The central 448 columns all contained paint on reopening. This checks continuity, with no claim of bitwise equivalence to an unsplit trajectory. Path subdivision resamples the spline. Inactive pages do not continuously solve relaxation or membrane waves. Sheet is for serial access by one painter. Export shades one strip at a time and uses a one-cell border to compute normals.

## 14B · RTX 5080

The moving solver keeps the current board, push buffers, roots, and both fibre states on the device. Recording samples and page transfers require host copies. Use Linux with an NVIDIA driver, NVRTC 12.8+ and matching builtins. Use the following comparison before a long run.

```sh
python -m tuft.compile
python -m studio.device14
MOBICAT_BACKEND=cuda python -m studio.demo14 build/studio14
```

The comparison warms each backend, then reports timings, relative layer error, RGB error and volume balance for two strokes and a blade. The thresholds are engineering checks. Atomic sums may differ. The CPU path and sm_120 compilation were exercised here. Hardware parity and speed are unverified. An unavailable GPU raises an error. A device brick count of -1 means unavailable.

## 14C–E · What moves, flows and reflects light

- Select Board(448, solver="studio") for a local study at 25 µm. Each tapered hair carries eight angular joints with two bend components and twist. Lag, splay and friction respond to the film and the eight nearest roots. Rest curvature varies by hair. This is a reduced rod model with local repulsion and wet adhesion. Arbitrary shaft crossings remain possible. The blade has rigid edge samples with separate oil reservoirs.
- Three persistent layers transport volume and nine spectral pigment coefficients. Deeper paint feels less surface shear. Every eight steps the active top film can expand into temporary 8 × 8 × 6 volumes under pressure. Offset blocks alternate. Each hair has a thinning bridge that can split on withdrawal. The model omits detached droplets, air entrainment and a globally resolved free surface.
- The macro camera shades measured mesh slopes with GGX reflection and a local approximation of lateral light scattering. Its geometry uses sampled shafts and tip positions. The final nine frames of each capture animate travel after separation. Sound is synthesized. The normal painting export retains its overhead light. Both comparison panels use the same macro camera and lights.

## Reproduce the film and the painting

```sh
d=build/studio14
python -m studio.rain14 "$d"
python -m studio.lantern14 "$d"
python -m studio.demo14 "$d"
python -m studio.rain14 "$d/full" --hybrid
python -m studio.cut14 "$d" "$d/export"
python -m studio.verify14 "$d/export"
python -m studio.audit14 "$d" > "$d/measurements.json"
```

Optional matched typography uses MOBICAT_FONTS pointing to a directory with inter/Inter_400Regular.ttf, inter/Inter_700Bold.ttf and playfair-display/PlayfairDisplay_400Regular_Italic.ttf.

The saved score stores decisions, calibration and pigment choices. The baseline rebuilds all 790 marks on an 1800 × 1800 dense board. The isolated macro study reconstructs the same pre-stroke paint by interpolating pigment mass and volume. It reruns mark 532 at 25 µm. The original post-stroke field is resampled to the same display grid. The two panels isolate the combined effect of solver and pitch. The full hybrid painting separately refines marks 532–536 at 27.78 µm and averages each result back by pigment mass and volume. The other 785 marks use the dense backend. The comparison in the film is the local study. Its fine grooves cannot be resolved in the 1800 px painting. No reference pixels enter the painting.

## 14F · Evidence and limits

The empty-brush control starts on 100 µm of wet blue. Both supply and pickup are disabled. The final depth spans about 16 to 191 µm with a volume change under 0.000001 µL. The knife removes about 0.328 µL and returns 0.205 µL. The other contact studies are logged in the measurements file. Capture wall times include rendering and writing frames.

For a scale and visual check, see [Mironova et al., Sensors 20, 6269 (2020), Figure 10](https://pmc.ncbi.nlm.nih.gov/articles/PMC7663586/#sensors-20-06269-f010). The audit searches the 70–600 µm band for the strongest cross-stroke component in a 61 × 160 cell interior patch. The peak is around 139 µm. Along-stroke roughness remains much smaller than across-stroke roughness. Simulated grooves look too parallel and continuous beside the published example. One peak within a selected band cannot establish agreement. Proper calibration needs a matching brush, load, substrate, speed, pressure and measured height maps. Use the audit to identify where the model needs more work.
