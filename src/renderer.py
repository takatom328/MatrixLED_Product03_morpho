from dataclasses import dataclass
import math
import time
import numpy as np
from PIL import Image

Color = tuple[int, int, int]
Palette = tuple[Color, Color, Color]
PoseColorProfile = dict[str, float]


@dataclass(frozen=True)
class RenderGrid:
    xx: np.ndarray
    yy: np.ndarray
    u: np.ndarray
    v: np.ndarray


@dataclass(frozen=True)
class MorphoMasks:
    """Estimated masks used by the shader.

    The current prototype derives these masks from the RGBA frame. Later, this
    can be replaced with loaded wing_mask / edge_mask / body_mask images without
    changing recoloring or shimmer code.
    """

    alpha: np.ndarray
    wing: np.ndarray
    edge: np.ndarray
    body: np.ndarray


def _luminance(rgb: np.ndarray) -> np.ndarray:
    return rgb[..., 0] * 0.2126 + rgb[..., 1] * 0.7152 + rgb[..., 2] * 0.0722


def _average_butterfly_luminance(frame: Image.Image) -> float:
    rgba = np.asarray(frame.convert("RGBA")).astype(np.float32)
    alpha = rgba[..., 3] > 10
    if not alpha.any():
        return 0.0
    return float(_luminance(rgba[..., :3])[alpha].mean())


def clamp_background_brightness(
    background: Color,
    butterfly_luminance: float,
    max_ratio: float,
) -> Color:
    """Keep background luminance safely below the butterfly luminance."""
    if max_ratio <= 0 or butterfly_luminance <= 0:
        return (0, 0, 0)

    bg = _color_array(background)
    bg_luminance = float(_luminance(bg.reshape(1, 1, 3))[0, 0])
    max_luminance = butterfly_luminance * max_ratio
    if bg_luminance <= max_luminance or bg_luminance <= 0:
        return tuple(int(round(channel)) for channel in bg)

    scale = max_luminance / bg_luminance
    clamped = np.clip(bg * scale, 0, 255)
    return tuple(int(round(channel)) for channel in clamped)


def alpha_composite_on_background(
    frame: Image.Image,
    background: Color = (0, 0, 0),
    max_background_brightness_ratio: float = 0.15,
) -> Image.Image:
    butterfly_luminance = _average_butterfly_luminance(frame)
    background = clamp_background_brightness(background, butterfly_luminance, max_background_brightness_ratio)
    bg = Image.new("RGBA", frame.size, (*background, 255))
    bg.alpha_composite(frame)
    return bg.convert("RGB")


def _visible_alpha_width(frame: Image.Image) -> int:
    alpha = np.asarray(frame.convert("RGBA").getchannel("A"))
    xs = np.where(alpha > 10)[1]
    if len(xs) == 0:
        return frame.width
    return int(xs.max() - xs.min() + 1)


def apply_pose_width_scale(frame: Image.Image, scale: float) -> Image.Image:
    """Horizontally squash a pose while keeping the LED canvas size fixed."""
    if 0.999 <= scale <= 1.001:
        return frame

    scale = max(0.05, min(scale, 2.0))
    src = frame.convert("RGBA")
    width, height = src.size
    scaled_width = max(1, round(width * scale))
    scaled = src.resize((scaled_width, height), Image.Resampling.LANCZOS)
    if scaled_width > width:
        left = (scaled_width - width) // 2
        scaled = scaled.crop((left, 0, left + width, height))
        scaled_width = width

    canvas = Image.new("RGBA", src.size, (0, 0, 0, 0))
    canvas.alpha_composite(scaled, ((width - scaled_width) // 2, 0))
    return canvas


def apply_pose_width_ratio(frame: Image.Image, target_ratio: float, reference_width: int) -> Image.Image:
    """Match this pose's visible width to a ratio of the open pose width."""
    current_width = _visible_alpha_width(frame)
    if current_width <= 0 or reference_width <= 0:
        return frame

    target_width = max(1.0, reference_width * target_ratio)
    return apply_pose_width_scale(frame, target_width / current_width)


def _color_array(color: Color) -> np.ndarray:
    return np.array(color, dtype=np.float32)


def _profile_value(profile: PoseColorProfile, key: str, default: float) -> float:
    return float(profile.get(key, default))


def _render_grid(height: int, width: int) -> RenderGrid:
    yy, xx = np.mgrid[0:height, 0:width]
    u = xx / max(1, width - 1)
    v = yy / max(1, height - 1)
    return RenderGrid(xx=xx, yy=yy, u=u, v=v)


def estimate_morpho_masks(rgba: np.ndarray, grid: RenderGrid) -> MorphoMasks:
    """Estimate wing, edge, and body masks from the current RGBA artwork."""
    rgb = rgba[..., :3]
    alpha = rgba[..., 3] / 255.0

    red = rgb[..., 0]
    green = rgb[..., 1]
    blue = rgb[..., 2]
    max_rgb = rgb.max(axis=2)

    blue_bias = np.clip((blue - red) / 140.0, 0.0, 1.0)
    cyan_bias = np.clip((blue + green * 0.45 - red * 1.15) / 170.0, 0.0, 1.0)
    brightness = np.clip((blue + green * 0.35) / 190.0, 0.0, 1.0)
    wing = np.clip((blue_bias * 0.65 + cyan_bias * 0.35) * brightness * alpha, 0.0, 1.0)

    dark = np.clip((118.0 - max_rgb) / 118.0, 0.0, 1.0) * alpha
    body_center = np.clip(1.0 - np.abs(grid.u - 0.5) * 9.0, 0.0, 1.0)
    body_height = np.clip(1.0 - np.abs(grid.v - 0.53) * 2.8, 0.0, 1.0)
    body = np.clip(dark * body_center * body_height, 0.0, 1.0)

    non_wing_alpha = np.clip(alpha - wing, 0.0, 1.0)
    edge = np.clip(non_wing_alpha * (0.25 + dark * 0.85) * (1.0 - body * 0.65), 0.0, 1.0)

    return MorphoMasks(alpha=alpha, wing=wing, edge=edge, body=body)


def _gradient_palette(grid: RenderGrid, phase: float, palette: Palette) -> np.ndarray:
    dark, mid, light = (_color_array(color) for color in palette)

    wing_center = np.clip(1.0 - 1.45 * np.abs(grid.u - 0.5) - 0.45 * np.abs(grid.v - 0.52), 0.0, 1.0)
    vertical_cyan = np.clip(1.0 - grid.v * 0.9, 0.0, 1.0)
    flap_glow = max(0.0, math.sin(phase)) ** 1.8
    highlight = np.clip(wing_center * 0.65 + vertical_cyan * 0.25 + flap_glow * wing_center * 0.35, 0.0, 1.0)

    base = dark * (1.0 - wing_center[..., None]) + mid * wing_center[..., None]
    return base * (1.0 - highlight[..., None]) + light * highlight[..., None]


def recolor_morpho_wings(
    rgba: np.ndarray,
    masks: MorphoMasks,
    grid: RenderGrid,
    phase: float,
    palette: Palette,
    strength: float,
) -> np.ndarray:
    """Recolor estimated wing pixels with a deep-blue to cyan gradient."""
    rgb = rgba[..., :3]
    gradient = _gradient_palette(grid, phase, palette)
    protected = np.clip(masks.body + masks.edge * 0.35, 0.0, 1.0)
    mix = np.clip(masks.wing * strength * (1.0 - protected * 0.75), 0.0, 1.0)
    recolored = rgb * (1.0 - mix[..., None]) + gradient * mix[..., None]
    return recolored


def apply_pose_color_profile(rgb: np.ndarray, masks: MorphoMasks, profile: PoseColorProfile) -> np.ndarray:
    brightness = _profile_value(profile, "brightness", 1.0)
    cyan_shift = _profile_value(profile, "cyan_shift", 0.0)
    purple_shift = _profile_value(profile, "purple_shift", 0.0)

    wing_mix = masks.wing[..., None]
    out = rgb * (1.0 + (brightness - 1.0) * wing_mix)

    cyan = np.zeros_like(out)
    cyan[...] = _color_array((20, 235, 255))
    purple = np.zeros_like(out)
    purple[...] = _color_array((82, 26, 170))

    out = out * (1.0 - cyan_shift * wing_mix) + cyan * (cyan_shift * wing_mix)
    out = out * (1.0 - purple_shift * wing_mix) + purple * (purple_shift * wing_mix)
    return np.clip(out, 0, 255)


def add_structural_shimmer(
    rgb: np.ndarray,
    masks: MorphoMasks,
    grid: RenderGrid,
    t: float,
    phase: float,
    shimmer_color: Color,
    strength: float,
) -> np.ndarray:
    """Add a lightweight placeholder shimmer that can later become real structure color.

    This does not try to simulate real nanostructure optics. It simply uses
    the estimated wing mask plus a few sin/noise fields to create:
      - cyan/blue structural-color shimmer
      - ridge-like bands
      - flap-phase brightness changes
    """
    if strength <= 0:
        return rgb

    # Ridge-like bands: diagonal phase field, animated slowly.
    ridge = 0.5 + 0.5 * np.sin(36.0 * (grid.u * 0.8 + grid.v * 0.25) + t * 3.0)

    # Broad wing glow: brighter near the center and during open/upstroke moments.
    cx = np.abs(grid.u - 0.5)
    cy = np.abs(grid.v - 0.52)
    center_glow = np.clip(1.0 - 1.65 * cx - 0.55 * cy, 0.0, 1.0)
    flap_shine = max(0.0, math.sin(phase)) ** 2.8

    # Tiny deterministic sparkle field.
    sparkle = np.sin((grid.xx * 12.9898 + grid.yy * 78.233 + t * 37.719)) * 43758.5453
    sparkle = sparkle - np.floor(sparkle)
    sparkle = (sparkle > 0.985).astype(np.float32)

    shimmer_mask = np.clip(masks.wing * (1.0 - masks.body) * (1.0 - masks.edge * 0.3), 0.0, 1.0)
    structural = (
        0.20 * ridge +
        0.45 * center_glow +
        0.55 * flap_shine * center_glow +
        0.35 * sparkle
    ) * shimmer_mask * strength

    overlay = np.zeros_like(rgb)
    overlay[...] = _color_array(shimmer_color)

    out = rgb * (1.0 - structural[..., None] * 0.35) + overlay * (structural[..., None] * 0.65)
    return np.clip(out, 0, 255)


def morpho_blue_shader(
    frame: Image.Image,
    t: float,
    phase: float,
    color_mode: str,
    palette: Palette,
    recolor_strength: float,
    shimmer_strength: float,
    shimmer_color: Color,
    pose_color_profile: PoseColorProfile,
) -> Image.Image:
    rgba = np.asarray(frame.convert("RGBA")).astype(np.float32)
    rgb = rgba[..., :3]

    h, w = rgba.shape[:2]
    grid = _render_grid(h, w)
    masks = estimate_morpho_masks(rgba, grid)

    if color_mode == "recolor":
        rgb = recolor_morpho_wings(rgba, masks, grid, phase, palette, recolor_strength)
    elif color_mode != "source":
        raise ValueError(f"Unsupported wing_color_mode: {color_mode!r}")

    rgb = apply_pose_color_profile(rgb, masks, pose_color_profile)
    shimmer_strength *= _profile_value(pose_color_profile, "shimmer", 1.0)

    out = add_structural_shimmer(
        rgb,
        masks,
        grid,
        t,
        phase,
        shimmer_color=shimmer_color,
        strength=shimmer_strength,
    )
    result = np.dstack([out, rgba[..., 3]]).astype(np.uint8)
    return Image.fromarray(result, "RGBA")


def render_frame(
    frames: list[Image.Image],
    frame_index: int,
    start_time: float,
    use_shader: bool = True,
    background: tuple[int, int, int] = (0, 0, 0),
    max_background_brightness_ratio: float = 0.15,
    wing_color_mode: str = "source",
    wing_palette: Palette = ((4, 18, 74), (0, 92, 190), (42, 230, 255)),
    recolor_strength: float = 0.9,
    structural_shimmer_strength: float = 0.35,
    structural_shimmer_color: Color = (90, 245, 255),
    pose_width_ratios: tuple[float, ...] = (),
    pose_color_profiles: tuple[PoseColorProfile, ...] = (),
    now: float | None = None,
) -> Image.Image:
    t = (time.monotonic() if now is None else now) - start_time
    pose_index = frame_index % len(frames)
    src = frames[pose_index]
    if pose_width_ratios:
        reference_width = _visible_alpha_width(frames[0])
        target_ratio = pose_width_ratios[pose_index % len(pose_width_ratios)]
        src = apply_pose_width_ratio(src, target_ratio, reference_width)
    pose_color_profile = pose_color_profiles[pose_index % len(pose_color_profiles)] if pose_color_profiles else {}
    phase = (frame_index / max(1, len(frames))) * math.tau

    if use_shader:
        src = morpho_blue_shader(
            src,
            t=t,
            phase=phase,
            color_mode=wing_color_mode,
            palette=wing_palette,
            recolor_strength=recolor_strength,
            shimmer_strength=structural_shimmer_strength,
            shimmer_color=structural_shimmer_color,
            pose_color_profile=pose_color_profile,
        )

    return alpha_composite_on_background(
        src,
        background=background,
        max_background_brightness_ratio=max_background_brightness_ratio,
    )
