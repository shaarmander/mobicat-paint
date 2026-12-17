# Mobicat Paint on location

## Live game window

Extract the entire Live folder. Keep film.js and camera.js beside the two HTML files. Use a desktop computer. No server or game plug-in is needed.

1. Open a windowed game, hide the interface and pick a stationary view of flat ground. Set the camera near eye level. Leave activity to the sides of center so it can pass behind the canvas. Keep the game running in the background.
2. Open Live.html in desktop Chrome or Edge. Select **Choose game window** and share just that window. You can also open a local clip at least as long as the painting. Check the crop at the opening and again five seconds in. A landscape source loses much of its width.
3. Select **Record take**. Recording starts at the opening regardless of the preview position. Keep this tab visible and the game unminimized. A hidden tab stops the take. Click **Save silent take** when it finishes. Use **Disconnect** to end sharing. Files and video stay on the computer.
4. Review the full take before adding music. The page requests 1080 × 1920 at 24 fps. Browser recording can vary in frame rate and duration. Output is MP4 or WebM depending on the installed encoder.

## OBS alternative

Set a 1080 × 1920 portrait canvas, center and crop Game Capture to fill it, and place a local Browser Source using OBS.html above it at 1080 × 1920. Mute the recording audio tracks. Enable **Refresh browser when scene becomes active** and switch into this scene after starting the recording. Trim the leading load time. Refresh the source to replay. Use the live page for the synchronized crop on the background. The OBS overlay leaves game camera control to the operator. If the window is black, check game visibility and try the other capture path.

## What moves

The foreground uses the studio's Blender easel, material history, palette and brush shots. The blank opening replaces the teaser. Each wide exposure uses a completed set of strokes. The final camera moves toward the painting and eases back. The foreground has a contact shadow and fixed daylight lighting. Its camera is independent of the game engine. Characters pass behind it. There is no scene depth, foreground occlusion, world tracking or in-game object. Keep the source camera stationary. The simulation is baked, so new art needs a new export.

## Rebuild another painting

Build a normal Studio.mp4 with the root oil workflow. From that same work folder, run

```bash
bash ../studio/field/build.sh
```

Requires the existing studio toolchain, Blender 4.3, GNU C++17 with OpenMP, Python, NumPy, Pillow, and FFmpeg with libvpx VP9. Use a trusted local work folder containing matching Studio.mp4, duration.txt, exposures.txt, oil.bin and palette.txt. The first build renders a daylight plate. Choose a new output directory as the first argument to rerender after changing the easel. The reusable files are in field/Live. The intermediate field/Easel.webm has a straight alpha channel. Decode it with libvpx-vp9 if checking in FFmpeg. Keep the generated movie, working files and game captures out of source control.

Run `python -m unittest studio.field.test_field` from the repository root for camera tests. Run `python ../studio/field/check.py field` in the painting work folder to inspect an export.
