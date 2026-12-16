# Planning an oil study

Compose the picture in passages. Start with the large value masses, then add edges where they matter. Use the corner of an existing brush for a narrow accent when it can reach the desired width. Set a ceiling for the study before laying out small details. The planner orders supplied strokes. It does not infer a composition from an image.

Each line is a JSON object with a part, brush, pigment and a sequence of [x, y, full width] control points. Coordinates are in quarter millimeters. The origin is at the upper left. This example paints two light strokes across a darker underpainting.

```jsonl
{"part":"block","tool":"flat","paint":"693826","path":[[70,180,42],[310,156,72],[590,147,50]]}
{"part":"light","tool":"filbert","paint":"e99852","path":[[180,169,12],[205,164,18],[290,156,3]]}
{"part":"light","tool":"round","paint":"fee5a1","path":[[325,154,7],[344,151,2]]}
```

Save as study.jsonl and run from the repository root.

```sh
python -m studio.routing study.jsonl --budget 3 --studio-brushes > routed.jsonl
python -m unittest studio.test_routing
```

* The input is a pre-timing score. Render camera poses, clocks and contact caches **after** routing. Keep contact-dependent strokes in separate passages when their order matters. The optional index field is renumbered. Other metadata passes through unchanged.
* Consecutive identical part labels form a passage. Conservative spline bounds constrain the order of overlapping marks. Independent marks compete on distance to the next start and brush or color changes. The original order wins if the weighted travel cost does not improve.
* The optional brush pass uses dynamic programming on the ordered marks. It balances rack changes against width preferences for a round, filbert and flat. Set close to true for a macro shot calibrated to the filbert. Omit this pass when bristle identity, knives or per-brush paint history matter.
* A budget violation raises an error before writing marks. Recompose or merge the lower-priority shapes by hand. There is no automated thinning pass.
* The JSON summary on stderr measures control-polygon distance, direct travel between endpoints and changes in brush type. The metric ignores curved lift paths and stops at the palette. Penalties are heuristics for planning, not calibrated robot times.

The code works on Python 3.11 with the standard library. It can be used independently of the oil renderer. A specific scene still needs its own paint loads, contact settings, camera rig and timeline.
