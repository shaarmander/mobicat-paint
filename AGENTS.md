# Mobicat Paint project guide

## New paintings

Every easel painting uses [physical oil](PHYSICAL.md). Wet, layered and atelier studies share the same solver. Use the sketchbook to record intentions and review selected regions. Run `make test-physical` after solver changes. Use the original source revision to reproduce an earlier recording.

Use the root `rebuild.sh` and [oil workflow](PAINTING.md) for new paintings and reels. Read [the planner](PLANNER.md) and [brush controls](session/BLENDING.md) before changing transfer physics. The repository carries the defaults across machines and chats. No prior chat, private files or downloaded project ZIP are required.

- Start from an authored sketch in the format of `examples/tide.json`. Use a distinct input filename for each subject. A reference can guide anatomy and color. The finished canvas must be built from simulated strokes.
- Use the default wet-on-wet preset. Block in broad masses first, mix adjacent wet shapes, let some edges disappear, then place a few sharp accents at the focal point. Group fur into planes and tufts. Avoid a complete redraw of each feature on every pass.
- Run `bash rebuild.sh plan --input examples/tide.json --strict` with your drawing path. Check the overlap, budget and warnings in plan.json. Recompose crowded passages before increasing a budget. The Amberlight limits are replay settings for that drawing only.
- Review the simulated image, per-stroke ledger and actual contact counts. Compare the new painting at phone size and up close. A transfer metric cannot determine artistic quality.
- Keep reels vertical, at most 90 seconds, in the Palm Salon easel scene by default. Use the default Studio.mp4 edit for each painting. Group related gestures by part so the camera can show consecutive contacts at approximately twice the old speed. Check features.json and review the actual film. Preserve gentle camera drift, changes in light, brush shadows and the final slow move. Keep clean mode available on request.
- For on-location game series, export the [live easel](studio/field/README.md) from the matching Studio work folder. Use a square painting and a silent vertical cut with a blank opening. Keep client files, footage and generated overlays out of commits.
- Use `--style layered` for an intentional comparison or a request for the prior style. Preserve the recorded studies and older standalone demos.
- Run `make test-paint` after planner changes. For solver or renderer changes, follow the integration checks in PAINTING.md. Keep work folders, binary caches, outputs and local Blender backups out of commits.
