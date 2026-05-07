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

For a full parameter-by-parameter guide, see
[`docs/config_reference.md`](docs/config_reference.md).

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
BACKGROUND_STONE_COLOR = (7, 9, 11)
BACKGROUND_MOSS_COLOR = (18, 54, 34)
BACKGROUND_SKY_REFLECTION_COLOR = (128, 188, 210)
MOSS_INTENSITY = 0.16
STONE_TEXTURE_INTENSITY = 0.28
SKY_REFLECTION_INTENSITY = 0.10
JAPANESE_GARDEN_BG_BLEND = 0.82
```

`background_max_brightness_ratio` keeps the background luminance capped at about
10-20% of the butterfly luminance. The default `0.15` means 15%.
`background_noise_strength` adds a very weak blue atmospheric field while
staying under that luminance cap.

The Japanese-garden background settings are abstract material cues rather than
literal scenery. `BACKGROUND_STONE_COLOR` shifts the flat black toward wet
stone / sumi black, `STONE_TEXTURE_INTENSITY` adds low-contrast mineral grain,
`MOSS_INTENSITY` introduces localized deep-green softness, and
`SKY_REFLECTION_INTENSITY` adds a few restrained pale-blue reflections as if
stone or water were catching the sky. Keep `JAPANESE_GARDEN_BG_BLEND` below
`1.0` if the background starts competing with the butterfly.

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

The full animation loop now starts from a quiet Japanese-garden ambience, moves
through a mercury-like mirror liquid, then transitions into the silver marble
field before the butterfly is visible:

```python
LOOP_TOTAL_DURATION_SEC = 10.0
PHASE_WATER_ONLY_RATIO = 0.12
PHASE_MERCURY_RATIO = 0.12
PHASE_MERCURY_TO_MARBLE_RATIO = 0.10
PHASE_MARBLE_BIRTH_RATIO = 0.11
PHASE_MARBLE_TO_BUTTERFLY_RATIO = 0.20
PHASE_VISIBLE_RATIO = 0.22
PHASE_BUTTERFLY_TO_MARBLE_RATIO = 0.13
PHASE_MARBLE_FADE_RATIO = 0.10

ENABLE_BUTTERFLY_EMERGENCE = True
EMERGENCE_NOISE_SCALE = 0.075
EMERGENCE_THRESHOLD_SOFTNESS = 0.22
EMERGENCE_EDGE_FIRST = 0.32
MARBLE_COLOR_REVEAL_DELAY = 0.34
DISSOLUTION_WATER_BLEND = 0.70
WATER_ONLY_RIPPLE_INTENSITY = 0.62
VISIBLE_BUTTERFLY_RIPPLE_INTENSITY = 0.44

ENABLE_MERCURY_PHASE = True
MERCURY_BASE_COLOR = (122, 132, 138)
MERCURY_HIGHLIGHT_COLOR = (238, 244, 246)
MERCURY_SHADOW_COLOR = (14, 17, 20)
MERCURY_REFLECTION_COLOR = (126, 170, 190)
MERCURY_INTENSITY = 0.82
MERCURY_ALPHA = 0.58
MERCURY_SMOOTHNESS = 0.78
MERCURY_FLOW_SPEED = 0.13
MERCURY_DISTORTION_STRENGTH = 1.15
MERCURY_SPECULAR_STRENGTH = 0.72
MERCURY_TO_MARBLE_BLEND = 0.74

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

ENABLE_FRACTURE_LAYER = True
FRACTURE_INTENSITY = 0.72
FRACTURE_ALPHA = 0.42
FRACTURE_LINE_THICKNESS = 1.45
FRACTURE_SCALE = 0.082
FRACTURE_COLOR_PALETTE = (
    (78, 245, 255),
    (34, 118, 255),
    (126, 92, 255),
    (226, 70, 216),
    (232, 238, 244),
)
FRACTURE_EMERGENCE_BOOST = 0.92
FRACTURE_DISSOLUTION_BOOST = 0.86
FRACTURE_VISIBLE_DECAY = 0.16
FRACTURE_ATTRACTION_TO_BUTTERFLY = 0.82
FRACTURE_ANIMATION_SPEED = 0.22
FRACTURE_BLEND_MODE = "screen"
FRACTURE_EDGE_BIAS = 0.66

ENABLE_CHROMATIC_CODE_LAYER = True
CHROMATIC_CODE_INTENSITY = 0.58
CHROMATIC_CODE_ALPHA = 0.34
CHROMATIC_CODE_SCALE = 0.045
CHROMATIC_CODE_CELL_SCALE = 0.095
CHROMATIC_CODE_DRIFT_SPEED = 0.11
CHROMATIC_CODE_WARP_STRENGTH = 1.25
CHROMATIC_CODE_COLOR_PALETTE = (
    (44, 235, 255),
    (22, 104, 255),
    (118, 80, 255),
    (224, 232, 240),
    (208, 64, 216),
)
CHROMATIC_CODE_WARM_ACCENT_BLEND = 0.18
CHROMATIC_CODE_EDGE_BLEND = 0.32
CHROMATIC_CODE_ATTRACTION_TO_BUTTERFLY = 0.72
CHROMATIC_CODE_IN_MERCURY_TO_MARBLE = 0.54
CHROMATIC_CODE_IN_MARBLE_BIRTH = 0.58
CHROMATIC_CODE_IN_EMERGENCE = 0.70
CHROMATIC_CODE_IN_VISIBLE = 0.08
CHROMATIC_CODE_IN_DISSOLUTION = 0.68

ENABLE_WARM_ACCENTS = True
WARM_ACCENT_PALETTE = (
    (255, 178, 64),
    (255, 216, 96),
    (255, 126, 58),
    (255, 92, 112),
)
WARM_ACCENT_INTENSITY = 0.52
WARM_ACCENT_ALPHA = 0.34
FRACTURE_WARM_BLEND = 0.30
MARBLE_WARM_BLEND = 0.075
WING_WARM_HIGHLIGHT_BLEND = 0.035
WARM_ACCENT_IN_EMERGENCE = 1.00
WARM_ACCENT_IN_VISIBLE = 0.10
WARM_ACCENT_IN_DISSOLUTION = 0.92

ENABLE_MAGENTA_ACCENT = True
MAGENTA_ACCENT_COLOR = (255, 24, 235)
MAGENTA_ACCENT_BOOST = 1.35
FRACTURE_MAGENTA_BLEND = 0.34
CHROMATIC_CODE_MAGENTA_BLEND = 0.44
MAGENTA_ACCENT_IN_VISIBLE = 0.06
MAGENTA_ACCENT_IN_TRANSITION = 1.00

ENABLE_PRISM_FLASH = True
PRISM_FLASH_INTENSITY = 0.72
PRISM_FLASH_ALPHA = 0.36
PRISM_FLASH_COLOR = (246, 252, 255)
PRISM_FLASH_WIDTH = 0.18
PRISM_FLASH_REFRACTION_BOOST = 1.15
PRISM_FLASH_FADE_SPEED = 0.86
PRISM_LAYER_FRONTMOST = True

ENABLE_SHATTER_TRANSITION = True
SHATTER_OFFSET_PIXELS = 7.0
SHATTER_GAP_WIDTH = 2.1
SHATTER_EDGE_GLOW = 0.38
SHATTER_PRISM_COLOR_BLEND = 0.84
SHATTER_HIT_FLASH = 0.92
SHATTER_JITTER_PIXELS = 1.0
SHATTER_DARKEN = 0.34
SHATTER_LEAK_ALPHA = 0.46
SHATTER_LEAK_INTENSITY = 0.82
SHATTER_LEAK_SPREAD = 6.8
SHATTER_CRACK_EROSION = 0.68
SHATTER_CRACK_SPREAD_PIXELS = 6.0
SHATTER_ASYMMETRY = 0.82
SHATTER_BRANCH_SPLIT = 0.62
SHATTER_UNEVEN_OFFSET = 0.70
SHATTER_RADIAL_BURST = 0.88
SHATTER_GLASS_HARDNESS = 0.86
SHATTER_IMPACT_RING = 0.72
SHATTER_BEVEL_SHADOW = 0.82
SHATTER_SPIDERWEB_INTENSITY = 0.92
SHATTER_WEB_RING_SPACING = 10.5
SHATTER_WEB_IRREGULARITY = 0.68
SHATTER_WEB_LOPSIDEDNESS = 0.82
SHATTER_WEB_MISSING_ARCS = 0.72
SHATTER_FRAME_EXIT_DRIFT = 2.35
SHATTER_FRAGMENT_TUMBLE = 1.25
SHATTER_OUTER_CRACK_THICKNESS = 1.25
SHATTER_CENTER_MICRO_CRACKS = 1.00
SHATTER_CRACK_RESIDUE_AFTER_EXIT = 0.04
```

Loop phases are `garden_stone_ambience`, `mercury_mirror_liquid`,
`mercury_to_marble`, `marble_birth`, `marble_to_butterfly`,
`butterfly_visible`, `butterfly_to_marble`, and
`marble_to_mercury_or_fade`. The mercury phase uses broad, smooth metallic
reflections instead of ripple lines: silver-white highlights, black-silver
shadows, and a faint sky-blue reflection slide like a liquid mirror. During
`mercury_to_marble`, the mirror surface loosens into faint veins before the
marble layer takes over. On the way out, the butterfly dissolves back to marble,
then the marble briefly regains a muted mercury gloss before returning to the
quiet garden-stone ambience.

Mercury tuning:

```text
MERCURY_ALPHA / MERCURY_INTENSITY        # overall mirror visibility
MERCURY_SMOOTHNESS                       # higher keeps it liquid-metal smooth
MERCURY_FLOW_SPEED                       # slow, sliding mirror movement
MERCURY_DISTORTION_STRENGTH              # broad surface deformation
MERCURY_SPECULAR_STRENGTH                # silver-white mirror flashes
MERCURY_TO_MARBLE_BLEND                  # how much the mirror veins loosen into marble
```

The optional fracture layer adds a cold prism-crack accent between the marble
and butterfly states. It is nearly absent in `water_only`, starts faintly during
`marble_birth`, becomes most visible in `marble_to_butterfly` and
`butterfly_to_marble`, and decays to a tiny trace while the butterfly is fully
visible. The pattern is procedural, using coarse crack-like lines plus a
cellular component so it remains readable at 128x128 without becoming a
constant VJ-style sparkle.

The chromatic code layer expands that idea from thin crack lines into unstable
color regions, like an LCD color layer melting into liquid marble. It uses
large, slow-moving cells plus warped color bands, then leaves the fracture layer
on top as a finer outline. It is strongest during `mercury_to_marble`,
`marble_birth`, `marble_to_butterfly`, and `butterfly_to_marble`; it is only a
small residue during `butterfly_visible` so the blue Morpho remains readable.
During emergence, `CHROMATIC_CODE_ATTRACTION_TO_BUTTERFLY` pulls those color
islands toward the wing silhouette.

Practical fracture tuning:

```text
FRACTURE_ALPHA / FRACTURE_INTENSITY      # overall visibility
FRACTURE_LINE_THICKNESS                  # line width for 128x128 readability
FRACTURE_SCALE                           # crack spacing
FRACTURE_EMERGENCE_BOOST                 # stronger during formation
FRACTURE_DISSOLUTION_BOOST               # stronger during collapse
FRACTURE_VISIBLE_DECAY                   # tiny residue during full butterfly
FRACTURE_ATTRACTION_TO_BUTTERFLY         # pull lines toward wing silhouette
FRACTURE_BLEND_MODE                      # screen, add, or lighten
```

Practical chromatic-code tuning:

```text
CHROMATIC_CODE_ALPHA / INTENSITY         # overall color-region visibility
CHROMATIC_CODE_SCALE                     # marble-flow size
CHROMATIC_CODE_CELL_SCALE                # color-cell size; keep coarse for 128x128
CHROMATIC_CODE_DRIFT_SPEED               # slow advection / drift
CHROMATIC_CODE_WARP_STRENGTH             # how much the cells melt
CHROMATIC_CODE_EDGE_BLEND                # thin boundary visibility
CHROMATIC_CODE_WARM_ACCENT_BLEND         # amber/gold/coral amount
CHROMATIC_CODE_IN_VISIBLE                # keep low so the butterfly stays dominant
```

Warm accents are intentionally sparse and phase-gated. Amber/gold/orange/coral
tones mostly appear inside the prism-crack layer during
`marble_to_butterfly` and `butterfly_to_marble`. The fully visible butterfly
keeps only a small warm residue so the blue Morpho color stays dominant.
`MARBLE_WARM_BLEND` and `WING_WARM_HIGHLIGHT_BLEND` are deliberately low:
raise them only if the 128x128 preview needs a little more color contrast.

Magenta accents are separate from the warm accents so they can be pushed quickly
without making the whole scene orange. `MAGENTA_ACCENT_BOOST` is the main quick
knob: raise it to make vivid magenta flash through the prism cracks and
chromatic code layer during transition phases. `MAGENTA_ACCENT_IN_VISIBLE` is
kept low so the fully visible blue butterfly stays dominant.

The prism flash layer adds a short, bright incident-light pulse during butterfly
formation and dissolution. It boosts the fracture/chromatic layers at the same
moment, so the white flash appears to split into cyan, violet, magenta, and
silver before fading away. `PRISM_FLASH_REFRACTION_BOOST` controls how strongly
that flash amplifies the color separation.

`PRISM_LAYER_FRONTMOST` changes the composition order. `False` keeps the prism
layers behind the front water membrane for a softer, submerged look. `True`
draws the chromatic code layer, fracture cracks, and prism flash after the front
water membrane, making the image read more like a cracked LCD surface.

The shatter transition is a short impact during `butterfly_to_marble`. It splits
the final image into four slightly offset pieces, opens dark crack gaps, and lets
cyan/magenta LCD color leak across the shard surfaces. `SHATTER_HIT_FLASH` is
the instant "break" flash, while `SHATTER_OFFSET_PIXELS` and
`SHATTER_GAP_WIDTH` control how physically separated the four LCD-like shards
feel. `SHATTER_LEAK_*` controls the glowing color bleed from the fragments, and
`SHATTER_CRACK_EROSION` / `SHATTER_CRACK_SPREAD_PIXELS` make the seam widen and
break down instead of remaining a clean fixed line. `SHATTER_ASYMMETRY`,
`SHATTER_BRANCH_SPLIT`, and `SHATTER_UNEVEN_OFFSET` keep the crack center,
branching, shard size, and shard movement from feeling evenly divided.
`SHATTER_RADIAL_BURST` changes the crack layout toward an impact-like radial
burst instead of a grid-like split. `SHATTER_GLASS_HARDNESS` shortens and
sharpens the cracks, while `SHATTER_IMPACT_RING` and `SHATTER_BEVEL_SHADOW`
add the small impact scar and dark/silver shard edges that make the surface feel
more brittle and hard. `SHATTER_SPIDERWEB_INTENSITY`,
`SHATTER_WEB_RING_SPACING`, and `SHATTER_WEB_IRREGULARITY` add broken ring
cracks around the impact point so the fracture reads more like spiderweb glass.
`SHATTER_WEB_LOPSIDEDNESS` and `SHATTER_WEB_MISSING_ARCS` keep those rings from
becoming clean circles by offsetting the ring radius and removing uneven arc
segments. `SHATTER_FRAME_EXIT_DRIFT` and `SHATTER_FRAGMENT_TUMBLE` push the
broken pieces outward after impact, allowing uneven fragments to leave the
128x128 frame instead of keeping the butterfly neatly centered.
`SHATTER_OUTER_CRACK_THICKNESS` makes cracks wider as they travel outward, while
`SHATTER_CENTER_MICRO_CRACKS` adds short, thin impact cracks near the center.
`SHATTER_CRACK_RESIDUE_AFTER_EXIT` controls how much fixed crack overlay remains
after fragments drift out of frame.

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
