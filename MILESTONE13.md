# Milestone 13 · Wet oil contact

Use the coupled solver for physical brush studies. The faster guide, dense and fine modes are still available. The earlier painting scores continue to select their own modes. The coupled mode requires a bristled brush. Start with a small board or a test coupon.

## Run a stroke

On Linux with GCC, OpenMP, Make and Python 3.11 or newer, install NumPy, SciPy and Pillow. Build the solver and the camera.

```sh
python -m pip install numpy scipy Pillow
make -j2 studio13
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=4
python - <<'PY'
from studio.oil import Board, Mark
with Board(448, solver="coupled") as b:
    m = Mark([(8,22,10),(36,22,10)], "da4926", tool="round",
             speed=80, pressure=1, load=80, pickup=.35)
    trace = b.mark(m)
    b.image().save("stroke.png")
    print(trace.steps, trace.ink, trace.pickup, b.ledger())
PY
```

A path key is (x, y, width) in quarter millimetres, including in the new mode. Speed is mm/s. Pressure is a dimensionless compression control. Load is a nominal film thickness in µm over the rack width and a 14 mm reference pull. The reservoir is finite even for an indefinitely long path. A fresh dip is the default. Pass `reload=False` in a subsequent Mark to retain each hair's remaining paint. To remove only by displacement, use a fresh brush with load and pickup both zero. The Painter and PaintBox interfaces support the new mode. The palette accounts for the whole dip, including residual paint at the end of a stroke.

The default pitch in coupled mode is 25 µm. Specify `span=side * pitch_um / 250` to change it. The supported study range is 15–30 µm. For example a 2,000 square board with span 200 represents 50 mm at 25 µm. Motion and flow are localized. The 44-float canvas state still resides at full pitch in memory. The 4,096 cell limit gives 102.4 mm at 25 µm. This release does not page a full 250 mm portrait through the solver.

## What is solved

1. **Continuous contact.** Resample the path at up to 0.72 cell of centre travel or 0.65 ms, whichever is shorter. Approach and release each use 24 further steps. Compression, the actual film surface, length variation and roll determine contact. Each hair uses a damped bending mode and a local neighbour correction.
2. **Hair loads.** Keep a tank and a small capillary bridge on each tip. Transport nine spectral K/S values with each parcel. Finite-rate pressure-dependent drainage and wet pickup allow a single pass to transfer pigment downstream. Each bridge stretches until its aspect threshold, then splits its remaining volume between the fibre and board.
3. **Local flow.** A moving rectangle follows the tip bundle. Three layers per cell have different tangential velocities. Layer exchange, face transport and yielding depend on pressure, shear, wetness, body and structure. Adjacent pairs exchange the same quantity of oil and spectral mass. The CPU orders tip scatters by root. GPU scatters use atomics.
4. **Canvas feedback.** A damped tensioned sheet yields toward the pressure field. Its displaced height changes contact and fluid pressure on the next step. `compliance=0` is the rigid control. At the end of a pass the sheet returns to rest. Use `board.wait(seconds)` for post-stroke short-time leveling.
5. **Surface formation.** Ridges are changes in stored oil depth. No periodic striation texture is applied. The camera intersects the surface mesh, uses normals for highlights, and renders individual tapered centreline approximations from the actual tip states. The final nine release frames lift the tool clear after separation.
6. **Verification.** Test pressure, speed, load, rheology, dry displacement, wet pickup, conservation, preview rollback, model feedback, timestep and pitch. The output JSON includes the benchmark inputs and results.

This is a reduced model with empirical coefficients. Its local layered flow does not resolve a general free 3D volume, entrained air or breaking airborne droplets. The bridge law approximates short filaments and pinch-off. Only active shafts have material exchange. Sizing a stroke far outside the natural ferrule width changes tip spacing. The current collision correction uses eight root neighbours per hair. These are numerical checks against controls, without experimental validation against a physical brush.

## Observe each step

Use `b.mark(m, samples=90, capture=callback)`. The callback receives a borrowed read-only view. Copy arrays while the callback runs. Cell layer heights are channels 0, 10 and 20. Substrate height and downward deflection are 30 and 31. Fibre channels 0–9 and 10–19 contain the tank and bridge. Height-equivalent units convert to µL with `trace.cell_ul`. The remaining fibre channels are x and y in pixels, gap, lag, splay in µm, normalized stress, radius in pixels, contact, withdrawal coefficient, weight, drag and wetness. `trace.fibres` contains the final state. The legacy guide summary is for compatibility only. Use the live callback for physical replay.

## Reproduce the experiments and film

```sh
python -m unittest studio.test_coupled studio.test_linen
make tuft-paint
python -m unittest studio.test_studio studio.test_salon
python -m studio.audit13 > round.json
python -m studio.flat13 > flat.json
python -m studio.demo13 build/oil13
python -m studio.cut13 build/oil13 build/export13
python -m studio.verify13 build/export13
```

The film needs FFmpeg with libx264 and AAC. For matched typography set MOBICAT_FONTS to a folder containing inter/Inter_400Regular.ttf, inter/Inter_700Bold.ttf and playfair-display/PlayfairDisplay_400Regular_Italic.ttf. DejaVu Sans is the fallback. Frames are deliberately slowed and compared by stroke progress. The sound is synthesized. The blue push experiment starts from a 100 µm wet layer with a contrasting stripe, with zero supply and pickup. The live chart is the film thickness across the central section. The final experiment starts with an unloaded brush and enables pickup. It moves red and yellow from an initial stripe onto bare canvas.

## RTX 5080

The kernels target sm_120 and use the Linux CUDA driver API. Provide NVRTC 12.8+ and its matching builtins, then run the following commands.

```sh
python -m tuft.compile
MOBICAT_BACKEND=cuda python -m studio.audit13 > gpu.json
```

The device build compiled. Hardware timing and parity remain unverified. Only the CPU was available for this film. Detailed captures read back the stroke rectangle and can be expensive. Atomic summation order can cause small differences. Compare physical metrics rather than expecting identical bytes.
