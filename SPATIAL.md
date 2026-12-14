# 3D replay

The camera follows an editable [artist project](ARTIST.md). It preserves the original board size while rendering views at a different resolution. No photograph, prepainted target, external model or graphics service is needed.

## Run

Install the Python dependencies in ARTIST.md, FFmpeg, Make and a C++17 compiler with OpenMP. The HTML viewer needs Pillow with WebP support. Build from the repository root.

```sh
make mobicat-paint view3d
make test-spatial
python3 spatial.py Night-Watch.json orbit.mp4
python3 spatial.py Night-Watch.json inspect.html
```

Supply your own saved JSON and unused output paths. Open the self-contained HTML in a WebGL browser. Drag to rotate, pinch or scroll to zoom, and double-tap to recenter. Pause and scrub to inspect one moment. Choose **Brush** to follow the tip, **Top** to look straight down, or **Orbit** to reset.

In Python, call `s.spatial('study.html')` or `s.spatial('study.mp4')` on a live Studio. MCP clients can call **replay_3d** with a fresh name. HTML is the default. Set interactive to false for MP4. Building larger projects can take several minutes and needs temporary disk space. The regular timelapse command and CLI remain available.

## Camera direction

The following settings reproduce the camera moves in the Night Watch study. The film's separate music and sound design are outside the exporter.

```python
from pathlib import Path
from artist import Project
from spatial import export

p = Project.model_validate_json(Path('Night-Watch.json').read_bytes())
export(p, 'study.mp4', speed=4.75, rates={
    15:.57, 38:.36, 123:.19, 124:.65, 172:.18, 173:.44,
    248:.19, 326:.27, 327:.6
}, closeups=[
    (15,15,418,29,57), (38,38,312,-22,53), (123,124,132,18,59),
    (172,173,149,-30,55), (248,248,124,14,58), (326,327,108,-12,61)
])
```

Rates multiply playback speed relative to the original movement and include the preceding lifted reach. The default limits gestures under 180 ms to 1.5×. Close-ups use the first and last stroke numbers, field width in board units, azimuth and inclination from overhead in degrees. The camera tracks a smoothed mean of the fiber tips. Output runs at 24 fps.

## What is physical

- The native solver records all nine positions per fiber, the two taper radii, tip pigments and film load. The board is a sequence of changed rectangles including RGB, local paint height and wet film sampled when updated. Camera position has no effect on the paint.
- The film renderer projects real strand positions, builds the clamp and lacquered handle as depth-tested meshes and casts a filtered brush shadow. The board has thickness. The CPU camera intersects the same triangle grid used for contact. The lighting approximates the appearance of ridges. The wood, metal and lighting are illustrative.
- The offline WebGL viewer trades detail for portability. It stores up to 80 representative strands per frame, a simpler shadow and compressed WebP canvas patches with quantized height stored in alpha. On devices with vertex texture fetch, an indexed mesh samples these heights at higher density in tracking mode. Devices without vertex texture fetch use a flat preview. It supports free orbit and silent scrubbing. It does not rerun the solver.
- Lifted travel uses the existing analytical height arc and relaxed strand shape. Tool changes and loading are instantaneous. Explicit drying waits advance the solver without adding idle video. Only fiber brushes are supported in this view. There is no simulated hand or palette.

The temporary MPC2 stream is an internal, little-endian renderer interchange. Keep the JSON as the editable source. Do not use untrusted binary captures as input.


## Surface contact (3A)

Height is measured in board units on a 1000-unit-wide support. A vertex has
height `0.03 * tooth + 0.052 * top / (1 + 0.08 * top)`, where `top` is the
medium-dependent sum of mobile, soluble and bound relief. This bounded
conversion is an artistic calibration. It does not change stored paint mass.
The same vertex has the same height for every brush. In native streams the
vertex height and both radii are float32 board units, and node positions
are float32 raster units. Regenerate any MPC1 caches from their projects.

Each link has a linearly tapered radius. The solver checks vertical clearance
under its centerline at each crossing of a triangle edge. It rotates the
link around the previous node to maintain its rest length, then repeats the
intersection check after paint transfer. The lift arc clears the free shape
of the relaxed brush. Film rendering traces each camera ray down through
the same triangles. RGB shading and specular highlights are illustrative.

This is continuous along a link at a fixed step. It does not test swept
volumes between steps or lateral collisions against steep banks. The
support remains rigid and wet paint uses a height constraint. Knife, rag
and foam use separate contact logic.

Run `make test-spatial` for the overpaint test or
`python3 test-surface.py painting.scene` for a saved MPC2 capture.
The independent test reconstructs each updated height patch, samples all
nine nodes and 15 interior points on each link, subtracts the local tapered
radius, and flags penetration over 0.0001 board units. It covers in-stroke
and airborne replay poses. It does not inspect unrecorded simulation ticks.
