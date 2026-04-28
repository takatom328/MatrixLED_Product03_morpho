# Morpho LED Project Prototype

This is a PC-first Python prototype for a Morpho butterfly animation intended
for a future 128x128 RGB LED matrix.

The current goal is to finish the preview and code structure before moving to
Raspberry Pi output:

- keep the butterfly shape in PNG frame assets
- add light and motion effects in code
- preview the 128x128 animation on PC with pygame
- keep the output layer swappable for later LED hardware work

## Folder layout

```text
morpho_led_project/
  assets/
    morpho/
      raw/       # original generated PNG assets
      frames/    # prepared 256px and 128px RGBA frames
      masks/     # alpha masks generated from frames
  src/
    main.py
    config.py
    asset_loader.py
    renderer.py
    preview_output.py
    led_output.py
  tools/
    prepare_assets.py
    export_preview_gif.py
  docs/
    morpho_preview_128.gif
    frame_contact_sheet.png
    notes.md
```

## Setup

```bash
cd morpho_led_project_prototype
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## Run preview

```bash
python src/main.py
```

This opens a scaled preview window. The rendered frame is still 128x128; the
window size is controlled by `scale` in `src/config.py`.

Press `q` or `Esc` to quit.

## Configuration

Edit `src/config.py` for the common preview settings:

```python
width = 128
height = 128
scale = 4
fps = 12
use_shader = True
background = (0, 0, 0)
background_max_brightness_ratio = 0.15
```

`background_max_brightness_ratio` keeps the background luminance capped at about
10-20% of the butterfly luminance. The default `0.15` means 15%.

Wing color can be switched between source-image color and code recoloring:

```python
wing_color_mode = "recolor"  # or "source"
recolor_strength = 0.92
wing_gradient_dark = (4, 18, 74)
wing_gradient_mid = (0, 92, 190)
wing_gradient_light = (42, 230, 255)
structural_shimmer_strength = 0.38
structural_shimmer_color = (90, 245, 255)
```

`wing_color_mode = "source"` keeps the original PNG colors and only applies the
lightweight shimmer when `use_shader` is enabled. `wing_color_mode = "recolor"`
uses the deep-blue to cyan gradient above for the estimated wing area.

Pose width can be adjusted per frame without changing the PNG assets:

```python
pose_width_ratios = (
    1.00,  # open
    0.88,  # half_down
    0.70,  # closed
    0.93,  # half_up
)
```

Each pose is horizontally scaled and centered back onto the 128x128 canvas. The
ratio is measured against the visible alpha width of the open pose.

Pose color can also be tuned frame by frame:

```python
pose_color_profiles = (
    {"brightness": 1.16, "cyan_shift": 0.22, "purple_shift": 0.00, "shimmer": 1.10},  # open
    {"brightness": 0.86, "cyan_shift": 0.04, "purple_shift": 0.04, "shimmer": 0.75},  # half_down
    {"brightness": 0.62, "cyan_shift": 0.00, "purple_shift": 0.34, "shimmer": 0.35},  # closed
    {"brightness": 1.20, "cyan_shift": 0.24, "purple_shift": 0.00, "shimmer": 2.10},  # half_up
)
```

## Mask Structure

`src/renderer.py` now keeps shader masks in a `MorphoMasks` structure:

```text
wing  # blue/cyan wing area, used for recoloring and shimmer
edge  # dark outline / non-wing contour area, protected from recoloring
body  # center body area, protected from recoloring and shimmer
```

These masks are currently estimated from each RGBA frame so the prototype stays
simple. Later, prepared `wing_mask`, `edge_mask`, and `body_mask` images can be
loaded and passed into the same rendering path.

The loop order is also defined there:

```text
morpho_000_open.png
morpho_001_half_down.png
morpho_002_closed.png
morpho_003_half_up.png
```

For each configured frame, the loader prefers a prepared size-specific file
such as `morpho_000_open_128.png` when available. If not, it falls back to the
base filename and resizes it in memory.

## Regenerate prepared assets

```bash
python tools/prepare_assets.py
```

The raw AI-generated files can include a checkerboard that is baked into the
image instead of real transparency. `prepare_assets.py` removes that background
heuristically and writes RGBA frames and alpha masks.

## Export preview GIF

```bash
python tools/export_preview_gif.py
```

This writes `docs/morpho_preview_128.gif` using the same frame order and FPS as
the PC preview.

## Next development steps

1. Check the 128x128 preview quality.
2. Adjust the frame sequence if the wing motion feels inconsistent.
3. Tune the lightweight Morpho-blue shader.
4. Replace `PreviewOutput` with a real `rpi-rgb-led-matrix` output class.

```
from rgbmatrix import RGBMatrix, RGBMatrixOptions
```
