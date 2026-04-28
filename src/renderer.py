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


def _soft_blue_background(
    size: tuple[int, int],
    background: Color,
    butterfly_luminance: float,
    max_background_brightness_ratio: float,
    noise_strength: float,
    t: float,
) -> Image.Image:
    background = clamp_background_brightness(background, butterfly_luminance, max_background_brightness_ratio)
    if noise_strength <= 0:
        return Image.new("RGBA", size, (*background, 255))

    width, height = size
    yy, xx = np.mgrid[0:height, 0:width]
    field = (
        0.55
        + 0.25 * np.sin(xx * 0.13 + yy * 0.07 + t * 0.9)
        + 0.20 * np.sin(xx * 0.05 - yy * 0.11 + t * 0.47 + 1.7)
    )
    field = np.clip(field, 0.0, 1.0)

    max_luma = butterfly_luminance * max_background_brightness_ratio * noise_strength
    blue = np.array((8, 28, 55), dtype=np.float32)
    blue_luma = float(_luminance(blue.reshape(1, 1, 3))[0, 0])
    if blue_luma > 0:
        blue *= max_luma / blue_luma

    base = _color_array(background).reshape(1, 1, 3)
    rgb = base + blue.reshape(1, 1, 3) * field[..., None]
    rgb_luma = _luminance(rgb)
    ceiling = max(0.0, butterfly_luminance * max_background_brightness_ratio)
    over = rgb_luma > ceiling
    if np.any(over):
        rgb[over] *= (ceiling / np.maximum(rgb_luma[over], 0.001))[..., None]

    alpha = np.full((height, width, 1), 255, dtype=np.float32)
    return Image.fromarray(np.dstack([np.clip(rgb, 0, 255), alpha]).astype(np.uint8), "RGBA")


def _water_ripple_field(
    size: tuple[int, int],
    t: float,
    speed: float,
    scale: float,
    intensity: float,
    line_thickness: float,
    secondary_speed: float,
    secondary_scale: float,
    secondary_intensity: float,
    distortion_strength: float,
    flow_shift: float,
    light_direction_mode: str,
) -> tuple[np.ndarray, RenderGrid]:
    width, height = size
    grid = _render_grid(height, width)

    # Screen-space caustics: no top-heavy gradient, so the light reads as a
    # front water membrane projected onto the butterfly.
    front_bias = 1.0
    if light_direction_mode != "front":
        front_bias = 0.85 + 0.15 * (1.0 - grid.v)

    x = grid.xx.astype(np.float32)
    y = grid.yy.astype(np.float32)
    slow_distortion = distortion_strength * (
        0.62 * np.sin(y * 0.055 + t * secondary_speed * math.tau * 0.8)
        + 0.38 * np.sin(x * 0.041 - t * speed * math.tau * 0.6 + 0.2)
    )
    primary_coord = x * scale + y * scale * 0.28 + slow_distortion + t * speed * 28.0 + flow_shift
    secondary_coord = (
        x * secondary_scale * 0.52
        - y * secondary_scale * 0.30
        - t * secondary_speed * 28.0
        + flow_shift * 0.55
        + distortion_strength * np.sin(x * 0.017 + y * 0.021 + t * 0.7)
    )

    primary = np.sin(primary_coord)
    secondary = np.sin(secondary_coord)
    interference = primary + secondary_intensity * secondary

    thickness = max(0.5, line_thickness)
    normalized_thickness = thickness / 8.0
    thin_lines = np.exp(-((np.abs(interference) / normalized_thickness) ** 2))
    soft_lines = np.exp(-((np.abs(primary) / (normalized_thickness * 2.2)) ** 2)) * 0.30
    ripple = np.clip((thin_lines + soft_lines) * intensity * front_bias, 0.0, 1.0)
    return ripple.astype(np.float32), grid


def apply_water_reflection_to_butterfly(
    frame: Image.Image,
    t: float,
    phase: float,
    enabled: bool,
    speed: float,
    scale: float,
    intensity: float,
    line_thickness: float,
    ripple_color: Color,
    secondary_speed: float,
    secondary_scale: float,
    secondary_intensity: float,
    distortion_strength: float,
    flow_shift: float,
    wing_reflection_blend: float,
    light_direction_mode: str,
) -> Image.Image:
    if not enabled or wing_reflection_blend <= 0 or intensity <= 0:
        return frame

    rgba = np.asarray(frame.convert("RGBA")).astype(np.float32)
    alpha = rgba[..., 3:4] / 255.0
    if alpha.max() <= 0:
        return frame

    ripple, grid = _water_ripple_field(
        frame.size,
        t=t,
        speed=speed,
        scale=scale,
        intensity=intensity,
        line_thickness=line_thickness,
        secondary_speed=secondary_speed,
        secondary_scale=secondary_scale,
        secondary_intensity=secondary_intensity,
        distortion_strength=distortion_strength,
        flow_shift=flow_shift,
        light_direction_mode=light_direction_mode,
    )
    masks = estimate_morpho_masks(rgba, grid)

    # The reflection lives on the wing surface, not as a white wash over the
    # whole insect. Closed poses show a little less caustic surface area.
    pose_visibility = 0.88 + 0.12 * (0.5 + 0.5 * math.cos(phase))
    reflection_mask = np.clip(
        ripple * masks.wing * (1.0 - masks.body) * (1.0 - masks.edge * 0.25) * pose_visibility,
        0.0,
        1.0,
    )
    blend = np.clip(reflection_mask * wing_reflection_blend, 0.0, 1.0)

    rgb = rgba[..., :3]
    silver = _color_array(ripple_color)
    rgb = rgb * (1.0 - blend[..., None]) + silver * blend[..., None]
    rgba[..., :3] = np.clip(rgb, 0, 255)
    return Image.fromarray(rgba.astype(np.uint8), "RGBA")


def apply_butterfly_emergence(
    frame: Image.Image,
    t: float,
    loop_phase: float,
    enabled: bool,
    butterfly_visibility: float,
    butterfly_color_strength: float,
    butterfly_edge_strength: float,
    water_merge_strength: float,
    emergence_noise_scale: float,
    emergence_threshold_softness: float,
    emergence_edge_first: float,
    dissolution_water_blend: float,
    ripple_color: Color,
) -> Image.Image:
    if not enabled:
        return frame

    rgba = np.asarray(frame.convert("RGBA")).astype(np.float32)
    alpha = rgba[..., 3] / 255.0
    if alpha.max() <= 0:
        return frame

    h, w = alpha.shape
    grid = _render_grid(h, w)
    masks = estimate_morpho_masks(rgba, grid)

    x = grid.xx.astype(np.float32)
    y = grid.yy.astype(np.float32)
    noise = (
        0.50
        + 0.28 * np.sin(x * emergence_noise_scale + y * emergence_noise_scale * 0.38 + t * 0.75)
        + 0.22 * np.sin(x * emergence_noise_scale * 0.43 - y * emergence_noise_scale * 0.81 - t * 0.47 + 1.6)
    )
    noise = np.clip(noise, 0.0, 1.0)

    softness = max(0.02, emergence_threshold_softness)
    reveal = np.clip((butterfly_visibility + noise - 1.0 + softness) / softness, 0.0, 1.0)
    edge_reveal = np.clip(reveal + emergence_edge_first * butterfly_edge_strength * (masks.edge + masks.body), 0.0, 1.0)
    alpha_gate = np.clip(reveal * masks.wing + edge_reveal * (masks.edge + masks.body), 0.0, 1.0)

    silver = _color_array(ripple_color)
    rgb = rgba[..., :3]
    luma = _luminance(rgb)[..., None]
    ghost = luma * 0.35 + silver.reshape(1, 1, 3) * 0.65
    color_mix = np.clip(butterfly_color_strength, 0.0, 1.0)
    rgb = ghost * (1.0 - color_mix) + rgb * color_mix

    if water_merge_strength > 0:
        rgb = rgb * (1.0 - water_merge_strength * dissolution_water_blend * masks.wing[..., None]) + silver * (
            water_merge_strength * dissolution_water_blend * masks.wing[..., None]
        )

    rgba[..., :3] = np.clip(rgb, 0, 255)
    rgba[..., 3] = np.clip(alpha * alpha_gate, 0.0, 1.0) * 255.0
    return Image.fromarray(rgba.astype(np.uint8), "RGBA")


def _marble_field(
    size: tuple[int, int],
    t: float,
    scale: float,
    speed: float,
    warp_strength: float,
    secondary_scale: float,
    secondary_speed: float,
) -> tuple[np.ndarray, RenderGrid]:
    width, height = size
    grid = _render_grid(height, width)
    x = grid.xx.astype(np.float32)
    y = grid.yy.astype(np.float32)

    warp = warp_strength * (
        0.55 * np.sin(y * secondary_scale + t * secondary_speed * 8.0)
        + 0.45 * np.sin((x + y) * secondary_scale * 0.58 - t * speed * 6.0 + 1.4)
    )
    veins = np.sin(x * scale + y * scale * 0.62 + warp + t * speed * 10.0)
    broad = np.sin(x * scale * 0.38 - y * scale * 0.52 - t * speed * 4.5)
    marble = 0.5 + 0.5 * np.sin(veins * 1.7 + broad * 0.9)
    marble = np.clip(marble, 0.0, 1.0)
    return marble.astype(np.float32), grid


def apply_marble_transition_overlay(
    frame: Image.Image,
    butterfly_alpha: Image.Image,
    t: float,
    enabled: bool,
    marble_visibility: float,
    marble_to_butterfly: float,
    marble_dissolve: float,
    marble_fade: float,
    scale: float,
    speed: float,
    warp_strength: float,
    intensity: float,
    alpha: float,
    color: Color,
    secondary_scale: float,
    secondary_speed: float,
    attraction: float,
    edge_reveal: float,
    dissolve_strength: float,
    fade_out: float,
) -> Image.Image:
    if not enabled or marble_visibility <= 0 or alpha <= 0 or intensity <= 0:
        return frame

    base = frame.convert("RGBA")
    marble, grid = _marble_field(
        base.size,
        t=t,
        scale=scale,
        speed=speed,
        warp_strength=warp_strength,
        secondary_scale=secondary_scale,
        secondary_speed=secondary_speed,
    )
    butterfly = np.asarray(butterfly_alpha.resize(base.size).convert("L")).astype(np.float32) / 255.0

    cx = np.abs(grid.u - 0.5)
    cy = np.abs(grid.v - 0.52)
    central_pool = np.clip(1.0 - 1.55 * cx - 0.82 * cy, 0.0, 1.0)
    edge_hint = np.clip(butterfly * (1.0 - central_pool * 0.35), 0.0, 1.0)
    attraction_mask = np.clip(
        central_pool * (1.0 - marble_to_butterfly)
        + butterfly * marble_to_butterfly * attraction
        + edge_hint * edge_reveal,
        0.0,
        1.0,
    )
    dissolve_spread = np.clip(central_pool * dissolve_strength * marble_dissolve + butterfly * (1.0 - marble_dissolve * 0.35), 0.0, 1.0)
    mask = np.clip(attraction_mask + dissolve_spread, 0.0, 1.0)

    thread = np.clip((marble - 0.36) / 0.44, 0.0, 1.0)
    fade = 1.0 - marble_fade * fade_out
    overlay_alpha = np.clip(thread * mask * marble_visibility * alpha * fade, 0.0, 0.82)

    silver = _color_array(color)
    cool_shadow = _color_array((72, 88, 102))
    rgb = cool_shadow * (1.0 - thread[..., None]) + silver * thread[..., None]
    overlay = Image.fromarray(
        np.dstack([np.clip(rgb * intensity, 0, 255), overlay_alpha[..., None] * 255.0]).astype(np.uint8),
        "RGBA",
    )
    base.alpha_composite(overlay)
    return base.convert("RGB")


def apply_front_water_ripple_overlay(
    frame: Image.Image,
    butterfly_alpha: Image.Image,
    t: float,
    enabled: bool,
    speed: float,
    scale: float,
    intensity: float,
    alpha: float,
    line_thickness: float,
    ripple_color: Color,
    secondary_speed: float,
    secondary_scale: float,
    secondary_intensity: float,
    distortion_strength: float,
    flow_shift: float,
    light_direction_mode: str,
) -> Image.Image:
    if not enabled or alpha <= 0 or intensity <= 0:
        return frame

    base = frame.convert("RGBA")
    ripple, _ = _water_ripple_field(
        base.size,
        t=t,
        speed=speed * 0.82,
        scale=scale,
        intensity=intensity,
        line_thickness=line_thickness,
        secondary_speed=secondary_speed,
        secondary_scale=secondary_scale,
        secondary_intensity=secondary_intensity,
        distortion_strength=distortion_strength,
        flow_shift=flow_shift,
        light_direction_mode=light_direction_mode,
    )

    butterfly = np.asarray(butterfly_alpha.resize(base.size).convert("L")).astype(np.float32) / 255.0
    # A faint whole-screen membrane, slightly more visible where it crosses the
    # butterfly so the two-layer construction reads at 128x128.
    overlay_alpha = np.clip(ripple * alpha * (0.28 + 0.72 * butterfly), 0.0, 0.72)
    rgb = np.zeros((base.height, base.width, 3), dtype=np.float32)
    rgb[...] = _color_array(ripple_color)
    overlay = Image.fromarray(
        np.dstack([rgb, overlay_alpha[..., None] * 255.0]).astype(np.uint8),
        "RGBA",
    )
    base.alpha_composite(overlay)
    return base.convert("RGB")


def alpha_composite_on_background(
    frame: Image.Image,
    background: Color = (0, 0, 0),
    max_background_brightness_ratio: float = 0.15,
    background_noise_strength: float = 0.0,
    background_water_ambience: float = 0.0,
    t: float = 0.0,
) -> Image.Image:
    butterfly_luminance = _average_butterfly_luminance(frame)
    bg = _soft_blue_background(
        frame.size,
        background,
        butterfly_luminance,
        max_background_brightness_ratio,
        max(background_noise_strength, background_water_ambience),
        t,
    )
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


def apply_natural_motion(
    frame: Image.Image,
    t: float,
    flap_phase: float,
    drift_x_amplitude: float,
    drift_y_amplitude: float,
    drift_x_period_seconds: float,
    drift_y_period_seconds: float,
    flap_bob_amplitude: float,
    rotation_amplitude_degrees: float,
    rotation_period_seconds: float,
) -> Image.Image:
    """Add small whole-body drift and rotation after wing shading."""
    if (
        drift_x_amplitude <= 0
        and drift_y_amplitude <= 0
        and rotation_amplitude_degrees <= 0
    ):
        return frame

    src = frame.convert("RGBA")
    width, height = src.size
    drift_x_hz = 1.0 / max(0.001, drift_x_period_seconds)
    drift_y_hz = 1.0 / max(0.001, drift_y_period_seconds)
    rotation_hz = 1.0 / max(0.001, rotation_period_seconds)
    dx = drift_x_amplitude * (
        0.82 * math.sin(math.tau * drift_x_hz * t + 0.8)
        + 0.18 * math.sin(math.tau * drift_x_hz * 1.73 * t + 2.1)
    )
    dy = drift_y_amplitude * (
        0.82 * math.sin(math.tau * drift_y_hz * t + 1.5)
        + 0.18 * math.sin(math.tau * drift_y_hz * 1.41 * t + 0.2)
    )
    dy -= flap_bob_amplitude * math.cos(flap_phase)
    angle = rotation_amplitude_degrees * (
        0.84 * math.sin(math.tau * rotation_hz * t + 0.4)
        + 0.16 * math.sin(math.tau * rotation_hz * 1.9 * t + 2.5)
    )

    rotated = src.rotate(angle, resample=Image.Resampling.BICUBIC, expand=False)
    canvas = Image.new("RGBA", src.size, (0, 0, 0, 0))
    offset_x = round(dx)
    offset_y = round(dy)
    src_left = max(0, -offset_x)
    src_top = max(0, -offset_y)
    dst_left = max(0, offset_x)
    dst_top = max(0, offset_y)
    paste_width = min(width - src_left, width - dst_left)
    paste_height = min(height - src_top, height - dst_top)
    if paste_width <= 0 or paste_height <= 0:
        return canvas

    cropped = rotated.crop((src_left, src_top, src_left + paste_width, src_top + paste_height))
    canvas.alpha_composite(cropped, (dst_left, dst_top))
    return canvas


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


def apply_asymmetric_highlight(
    rgb: np.ndarray,
    masks: MorphoMasks,
    grid: RenderGrid,
    t: float,
    strength: float,
) -> np.ndarray:
    if strength <= 0:
        return rgb

    left = np.clip((0.5 - grid.u) * 2.0, 0.0, 1.0)
    right = np.clip((grid.u - 0.5) * 2.0, 0.0, 1.0)
    shimmer = math.sin(t * 1.37 + 0.6)
    left_gain = 1.0 + strength * (0.45 + 0.25 * shimmer) * left * masks.wing
    right_gain = 1.0 - strength * (0.18 + 0.14 * shimmer) * right * masks.wing
    return np.clip(rgb * (left_gain * right_gain)[..., None], 0, 255)


def apply_cyan_highlight_band(
    rgb: np.ndarray,
    masks: MorphoMasks,
    grid: RenderGrid,
    t: float,
    strength: float,
) -> np.ndarray:
    if strength <= 0:
        return rgb

    band_center = 0.47 + 0.025 * math.sin(t * 0.83 + 0.4)
    diagonal = grid.v - 0.18 * (grid.u - 0.5)
    band = np.exp(-((diagonal - band_center) ** 2) / (2.0 * 0.115 ** 2))
    side_bias = 1.0 + 0.12 * np.sin((grid.u - 0.5) * math.pi + t * 0.9)
    mask = np.clip(band * side_bias * masks.wing * (1.0 - masks.body), 0.0, 1.0)

    cyan = np.zeros_like(rgb)
    cyan[...] = _color_array((58, 230, 255))
    return np.clip(rgb * (1.0 - strength * mask[..., None]) + cyan * (strength * mask[..., None]), 0, 255)


def add_structural_shimmer(
    rgb: np.ndarray,
    masks: MorphoMasks,
    grid: RenderGrid,
    t: float,
    phase: float,
    shimmer_color: Color,
    strength: float,
    phase_brightness: float,
    highlight_drift_strength: float,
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
    highlight_center = 0.5 + highlight_drift_strength * math.sin(t * 1.19 + phase * 0.37)
    cx = np.abs(grid.u - highlight_center)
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
    ) * shimmer_mask * strength * phase_brightness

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
    phase_brightness: float,
    asymmetry_strength: float,
    highlight_drift_strength: float,
    cyan_highlight_band_strength: float,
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
    rgb *= 1.0 + (phase_brightness - 1.0) * masks.wing[..., None]
    rgb = apply_cyan_highlight_band(rgb, masks, grid, t, cyan_highlight_band_strength)
    rgb = apply_asymmetric_highlight(rgb, masks, grid, t, asymmetry_strength)
    shimmer_strength *= _profile_value(pose_color_profile, "shimmer", 1.0)

    out = add_structural_shimmer(
        rgb,
        masks,
        grid,
        t,
        phase,
        shimmer_color=shimmer_color,
        strength=shimmer_strength,
        phase_brightness=phase_brightness,
        highlight_drift_strength=highlight_drift_strength,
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
    background_noise_strength: float = 0.0,
    enable_water_ripple_overlay: bool = False,
    water_ripple_speed: float = 0.42,
    water_ripple_scale: float = 5.8,
    water_ripple_intensity: float = 0.34,
    water_ripple_alpha: float = 0.18,
    water_ripple_line_thickness: float = 0.105,
    water_ripple_color: Color = (218, 224, 226),
    water_ripple_secondary_speed: float = 0.23,
    water_ripple_secondary_scale: float = 9.2,
    water_ripple_secondary_intensity: float = 0.25,
    water_surface_distortion_strength: float = 0.22,
    wing_reflection_blend: float = 0.26,
    background_water_ambience: float = 0.0,
    light_direction_mode: str = "front",
    enable_flap_driven_water: bool = False,
    flap_response: float = 0.0,
    flap_velocity: float = 0.0,
    flap_to_ripple_intensity: float = 0.35,
    flap_to_ripple_alpha: float = 0.20,
    flap_to_distortion: float = 0.30,
    flap_to_flow_shift: float = 1.5,
    enable_butterfly_emergence: bool = False,
    loop_phase: float = 0.0,
    butterfly_visibility: float = 1.0,
    butterfly_color_strength: float = 1.0,
    butterfly_edge_strength: float = 1.0,
    water_merge_strength: float = 0.0,
    ripple_intensity_scale: float = 1.0,
    emergence_noise_scale: float = 0.075,
    emergence_threshold_softness: float = 0.22,
    emergence_edge_first: float = 0.32,
    dissolution_water_blend: float = 0.70,
    enable_marble_transition: bool = False,
    marble_visibility: float = 0.0,
    marble_to_butterfly: float = 0.0,
    marble_dissolve: float = 0.0,
    marble_fade: float = 0.0,
    marble_scale: float = 0.055,
    marble_speed: float = 0.18,
    marble_warp_strength: float = 1.8,
    marble_intensity: float = 0.72,
    marble_alpha: float = 0.52,
    marble_color: Color = (214, 220, 224),
    marble_secondary_scale: float = 0.095,
    marble_secondary_speed: float = 0.09,
    marble_to_butterfly_attraction: float = 0.88,
    marble_edge_reveal: float = 0.42,
    butterfly_to_marble_dissolve: float = 0.78,
    marble_fade_out: float = 0.92,
    wing_color_mode: str = "source",
    wing_palette: Palette = ((4, 18, 74), (0, 92, 190), (42, 230, 255)),
    recolor_strength: float = 0.9,
    structural_shimmer_strength: float = 0.35,
    structural_shimmer_color: Color = (90, 245, 255),
    cyan_highlight_band_strength: float = 0.08,
    pose_width_ratios: tuple[float, ...] = (),
    pose_color_profiles: tuple[PoseColorProfile, ...] = (),
    drift_x_amplitude: float = 0.0,
    drift_y_amplitude: float = 0.0,
    drift_x_period_seconds: float = 3.1,
    drift_y_period_seconds: float = 2.2,
    flap_bob_amplitude: float = 0.0,
    rotation_amplitude_degrees: float = 0.0,
    rotation_period_seconds: float = 2.6,
    flap_brightness_strength: float = 0.18,
    asymmetry_strength: float = 0.0,
    highlight_drift_strength: float = 0.0,
    cycle_progress: float | None = None,
    pose_progress: float = 0.0,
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
    pose_phase = (pose_index + min(max(pose_progress, 0.0), 1.0) * 0.25) / max(1, len(frames))
    phase = (cycle_progress if cycle_progress is not None else pose_phase) * math.tau
    pose_flap_phase = (pose_index / max(1, len(frames))) * math.tau
    phase_brightness = 1.0 + flap_brightness_strength * math.cos(pose_flap_phase)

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
            phase_brightness=phase_brightness,
            asymmetry_strength=asymmetry_strength,
            highlight_drift_strength=highlight_drift_strength,
            cyan_highlight_band_strength=cyan_highlight_band_strength,
        )

    src = apply_natural_motion(
        src,
        t=t,
        flap_phase=pose_flap_phase,
        drift_x_amplitude=drift_x_amplitude,
        drift_y_amplitude=drift_y_amplitude,
        drift_x_period_seconds=drift_x_period_seconds,
        drift_y_period_seconds=drift_y_period_seconds,
        flap_bob_amplitude=flap_bob_amplitude,
        rotation_amplitude_degrees=rotation_amplitude_degrees,
        rotation_period_seconds=rotation_period_seconds,
    )

    response = max(0.0, min(1.0, flap_response if enable_flap_driven_water else 0.0))
    response_direction = 1.0 if flap_velocity >= 0 else -1.0
    reactive_intensity = water_ripple_intensity * max(0.0, ripple_intensity_scale) * (1.0 + flap_to_ripple_intensity * response)
    reactive_alpha = min(1.0, water_ripple_alpha * (1.0 + flap_to_ripple_alpha * response))
    reactive_distortion = water_surface_distortion_strength * (1.0 + flap_to_distortion * response)
    reactive_blend = min(1.0, wing_reflection_blend * (1.0 + flap_to_ripple_intensity * response * 0.85))
    reactive_flow_shift = flap_to_flow_shift * response * response_direction

    src = apply_water_reflection_to_butterfly(
        src,
        t=t,
        phase=pose_flap_phase,
        enabled=enable_water_ripple_overlay,
        speed=water_ripple_speed,
        scale=water_ripple_scale,
        intensity=reactive_intensity,
        line_thickness=water_ripple_line_thickness,
        ripple_color=water_ripple_color,
        secondary_speed=water_ripple_secondary_speed,
        secondary_scale=water_ripple_secondary_scale,
        secondary_intensity=water_ripple_secondary_intensity,
        distortion_strength=reactive_distortion,
        flow_shift=reactive_flow_shift,
        wing_reflection_blend=reactive_blend,
        light_direction_mode=light_direction_mode,
    )
    src = apply_butterfly_emergence(
        src,
        t=t,
        loop_phase=loop_phase,
        enabled=enable_butterfly_emergence,
        butterfly_visibility=butterfly_visibility,
        butterfly_color_strength=butterfly_color_strength,
        butterfly_edge_strength=butterfly_edge_strength,
        water_merge_strength=water_merge_strength,
        emergence_noise_scale=emergence_noise_scale,
        emergence_threshold_softness=emergence_threshold_softness,
        emergence_edge_first=emergence_edge_first,
        dissolution_water_blend=dissolution_water_blend,
        ripple_color=water_ripple_color,
    )
    butterfly_alpha = src.getchannel("A")

    frame = alpha_composite_on_background(
        src,
        background=background,
        max_background_brightness_ratio=max_background_brightness_ratio,
        background_noise_strength=background_noise_strength,
        background_water_ambience=background_water_ambience,
        t=t,
    )
    frame = apply_marble_transition_overlay(
        frame,
        butterfly_alpha=butterfly_alpha,
        t=t,
        enabled=enable_marble_transition,
        marble_visibility=marble_visibility,
        marble_to_butterfly=marble_to_butterfly,
        marble_dissolve=marble_dissolve,
        marble_fade=marble_fade,
        scale=marble_scale,
        speed=marble_speed,
        warp_strength=marble_warp_strength,
        intensity=marble_intensity,
        alpha=marble_alpha,
        color=marble_color,
        secondary_scale=marble_secondary_scale,
        secondary_speed=marble_secondary_speed,
        attraction=marble_to_butterfly_attraction,
        edge_reveal=marble_edge_reveal,
        dissolve_strength=butterfly_to_marble_dissolve,
        fade_out=marble_fade_out,
    )
    return apply_front_water_ripple_overlay(
        frame,
        butterfly_alpha=butterfly_alpha,
        t=t,
        enabled=enable_water_ripple_overlay,
        speed=water_ripple_speed,
        scale=water_ripple_scale,
        intensity=reactive_intensity,
        alpha=reactive_alpha,
        line_thickness=water_ripple_line_thickness,
        ripple_color=water_ripple_color,
        secondary_speed=water_ripple_secondary_speed,
        secondary_scale=water_ripple_secondary_scale,
        secondary_intensity=water_ripple_secondary_intensity,
        distortion_strength=reactive_distortion,
        flow_shift=reactive_flow_shift,
        light_direction_mode=light_direction_mode,
    )
