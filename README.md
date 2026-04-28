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
fps = 60
gif_fps = 24
use_shader = True
background = (0, 0, 0)
background_max_brightness_ratio = 0.15
background_noise_strength = 0.018
```

`background_max_brightness_ratio` keeps the background luminance capped at about
10-20% of the butterfly luminance. The default `0.15` means 15%.
`background_noise_strength` adds a very weak blue atmospheric field while
staying under that luminance cap.

Water ripple overlay settings create a thin front-surface membrane and a
matching reflection projected onto the wing surface:

```python
ENABLE_WATER_RIPPLE_OVERLAY = True
WATER_RIPPLE_PRESET = "visibility_check"
WATER_RIPPLE_SPEED = 0.16
WATER_RIPPLE_SCALE = 0.04
WATER_RIPPLE_INTENSITY = 0.50
WATER_RIPPLE_ALPHA = 0.38
WATER_RIPPLE_LINE_THICKNESS = 2.2
WATER_RIPPLE_COLOR = (210, 220, 230)
WATER_RIPPLE_SECONDARY_SPEED = 0.07
WATER_RIPPLE_SECONDARY_SCALE = 0.075
WATER_RIPPLE_SECONDARY_INTENSITY = 0.25
WATER_SURFACE_DISTORTION_STRENGTH = 1.5
WING_REFLECTION_BLEND = 0.45
BACKGROUND_WATER_AMBIENCE = 0.10
LIGHT_DIRECTION_MODE = "front"
```

The water light is intentionally silver/gray rather than saturated blue. It is
generated in screen space so it reads as a front layer passing over the butterfly
instead of a top-down underwater beam. `WING_REFLECTION_BLEND` controls how much
of that front ripple appears on the wing surface, while `WATER_RIPPLE_ALPHA`
controls the transparent membrane in front of the whole image.

Flap-driven water response lets the butterfly disturb the front water membrane:

```python
ENABLE_FLAP_DRIVEN_WATER = True
FLAP_TO_RIPPLE_INTENSITY = 0.35
FLAP_TO_RIPPLE_ALPHA = 0.20
FLAP_TO_DISTORTION = 0.30
FLAP_TO_FLOW_SHIFT = 1.5
FLAP_RESPONSE_SMOOTHING = 0.12
FLAP_RESPONSE_DECAY = 0.90
FLAP_RESPONSE_DELAY_SEC = 0.15
```

The renderer derives `flap_amount`, `flap_phase`, and `flap_velocity` from the
non-uniform flap timing. The water response uses delayed absolute velocity, so
the ripple grows slightly after a wing movement and then decays instead of
snapping on/off.

The full animation loop now transitions through a silver marble field before
and after the butterfly is visible:

```python
LOOP_TOTAL_DURATION_SEC = 8.0
PHASE_WATER_ONLY_RATIO = 0.16
PHASE_MARBLE_BIRTH_RATIO = 0.14
PHASE_MARBLE_TO_BUTTERFLY_RATIO = 0.22
PHASE_VISIBLE_RATIO = 0.28
PHASE_BUTTERFLY_TO_MARBLE_RATIO = 0.14
PHASE_MARBLE_FADE_RATIO = 0.06

ENABLE_BUTTERFLY_EMERGENCE = True
EMERGENCE_NOISE_SCALE = 0.075
EMERGENCE_THRESHOLD_SOFTNESS = 0.22
EMERGENCE_EDGE_FIRST = 0.32
MARBLE_COLOR_REVEAL_DELAY = 0.34
DISSOLUTION_WATER_BLEND = 0.70
WATER_ONLY_RIPPLE_INTENSITY = 0.62
VISIBLE_BUTTERFLY_RIPPLE_INTENSITY = 0.44

ENABLE_MARBLE_TRANSITION = True
MARBLE_SCALE = 0.055
MARBLE_SPEED = 0.18
MARBLE_WARP_STRENGTH = 1.8
MARBLE_INTENSITY = 0.72
MARBLE_ALPHA = 0.52
MARBLE_COLOR = (214, 220, 224)
MARBLE_SECONDARY_SCALE = 0.095
MARBLE_SECONDARY_SPEED = 0.09
MARBLE_TO_BUTTERFLY_ATTRACTION = 0.88
MARBLE_EDGE_REVEAL = 0.42
BUTTERFLY_TO_MARBLE_DISSOLVE = 0.78
MARBLE_FADE_OUT = 0.92
```

Loop phases are `water_only`, `marble_birth`, `marble_to_butterfly`,
`butterfly_visible`, `butterfly_to_marble`, and `marble_fade_to_water`.
`marble_birth` creates an abstract silver-gray fluid shape before the butterfly
is readable. `marble_to_butterfly` attracts that field into the butterfly mask:
edge/silver structure appears first, then the blue wing color. On the way out,
`butterfly_to_marble` weakens the blue first and lets the silhouette loosen back
into a silver marble field before `marble_fade_to_water` returns to water-only.

Preset reference values are available in `WATER_RIPPLE_PRESETS`:

```text
subtle
ethereal
silver_caustics
visibility_check
```

Wing color can be switched between source-image color and code recoloring:

```python
wing_color_mode = "recolor"  # or "source"
recolor_strength = 0.92
wing_gradient_dark = (4, 18, 74)
wing_gradient_mid = (0, 92, 190)
wing_gradient_light = (42, 230, 255)
structural_shimmer_strength = 0.38
structural_shimmer_color = (90, 245, 255)
cyan_highlight_band_strength = 0.08
```

`wing_color_mode = "source"` keeps the original PNG colors and only applies the
lightweight shimmer when `use_shader` is enabled. `wing_color_mode = "recolor"`
uses the deep-blue to cyan gradient above for the estimated wing area.

The flap rhythm is intentionally non-uniform:

```python
frame_hold_seconds = (
    0.120,  # open
    0.070,  # half_down
    0.050,  # closed
    0.090,  # half_up
)
```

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
    {"brightness": 1.14, "cyan_shift": 0.18, "purple_shift": 0.00, "shimmer": 1.05},  # open
    {"brightness": 0.98, "cyan_shift": 0.06, "purple_shift": 0.02, "shimmer": 0.90},  # half_down
    {"brightness": 0.89, "cyan_shift": 0.00, "purple_shift": 0.14, "shimmer": 0.65},  # closed
    {"brightness": 1.05, "cyan_shift": 0.12, "purple_shift": 0.00, "shimmer": 1.18},  # half_up
)
```

Whole-body natural motion is subtle and applied after wing shading:

```python
drift_x_amplitude = 1.0
drift_y_amplitude = 3.0
drift_x_period_seconds = 3.1
drift_y_period_seconds = 2.2
flap_bob_amplitude = 0.25
rotation_amplitude_degrees = 2.0
rotation_period_seconds = 2.6
flap_brightness_strength = 0.0
asymmetry_strength = 0.05
highlight_drift_strength = 0.03
```

The drift uses layered sine motion so it feels less mechanical while staying
within the requested amplitudes. `asymmetry_strength` adds a small left/right
highlight difference, and `cyan_highlight_band_strength` adds a subtle interior
cyan band at about 8% strength.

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
