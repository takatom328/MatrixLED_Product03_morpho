# Morpho LED prototype notes

## Current frame sequence

- `morpho_000_open.png`
- `morpho_001_half_down.png`
- `morpho_002_closed.png`
- `morpho_003_half_up.png`

This is a first prototype sequence. The generated images are not perfectly
consistent, so the next refinement step is to either:
1. create more consistent AI-generated frames, or
2. derive in-between poses by transforming one base image.

## Current limitation

The source images from image generation include a visible checkerboard rather
than true alpha in some cases. `tools/prepare_assets.py` heuristically removes
that light checker/white background and writes RGBA PNGs.

## Next target

Use these prepared frames to test:
- PNG loop playback
- 128x128 downsampling quality
- Morpho-blue shimmer shader
- eventual rpi-rgb-led-matrix output
