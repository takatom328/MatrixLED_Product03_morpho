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


def _smoothstep_array(value: np.ndarray) -> np.ndarray:
    value = np.clip(value, 0.0, 1.0)
    return value * value * (3.0 - 2.0 * value)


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
    stone_color: Color = (7, 9, 11),
    moss_color: Color = (18, 54, 34),
    sky_reflection_color: Color = (128, 188, 210),
    moss_intensity: float = 0.0,
    stone_texture_intensity: float = 0.0,
    sky_reflection_intensity: float = 0.0,
    japanese_garden_bg_blend: float = 0.0,
) -> Image.Image:
    background = clamp_background_brightness(background, butterfly_luminance, max_background_brightness_ratio)
    garden_blend = max(0.0, min(1.0, japanese_garden_bg_blend))
    if noise_strength <= 0 and garden_blend <= 0:
        return Image.new("RGBA", size, (*background, 255))

    width, height = size
    yy, xx = np.mgrid[0:height, 0:width]
    base = _color_array(background).reshape(1, 1, 3)

    if garden_blend > 0:
        stone = _color_array(stone_color).reshape(1, 1, 3)
        base = base * (1.0 - garden_blend) + stone * garden_blend

    rgb = np.repeat(np.repeat(base, height, axis=0), width, axis=1)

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

    rgb = rgb + blue.reshape(1, 1, 3) * field[..., None]

    if garden_blend > 0:
        stone_texture = (
            0.48
            + 0.22 * np.sin(xx * 0.23 + yy * 0.17 + t * 0.12)
            + 0.18 * np.sin(xx * 0.071 - yy * 0.19 - t * 0.08 + 2.1)
            + 0.12 * np.sin((xx + yy) * 0.041 + t * 0.05)
        )
        stone_texture = np.clip(stone_texture, 0.0, 1.0)
        stone_gain = 1.0 + (stone_texture - 0.5) * stone_texture_intensity * garden_blend
        rgb *= stone_gain[..., None]

        moss_field = (
            0.50
            + 0.30 * np.sin(xx * 0.034 + yy * 0.051 + t * 0.10)
            + 0.24 * np.sin(xx * 0.061 - yy * 0.027 - t * 0.06 + 1.9)
            + 0.18 * np.sin((xx - yy) * 0.023 + t * 0.04 + 0.7)
        )
        moss_field = np.clip((moss_field - 0.56) / 0.44, 0.0, 1.0)
        moss_field *= np.clip(1.0 - np.abs((xx / max(1, width - 1)) - 0.42) * 1.1, 0.0, 1.0)
        moss = _color_array(moss_color).reshape(1, 1, 3)
        moss_mix = np.clip(moss_field * moss_intensity * garden_blend, 0.0, 0.26)
        rgb = rgb * (1.0 - moss_mix[..., None]) + moss * moss_mix[..., None]

        sky_lines = (
            np.exp(-((np.abs(np.sin(xx * 0.055 + yy * 0.018 + t * 0.35)) / 0.18) ** 2)) * 0.70
            + np.exp(-((np.abs(np.sin(xx * 0.021 - yy * 0.046 - t * 0.22 + 1.2)) / 0.16) ** 2)) * 0.30
        )
        sky_lines *= np.clip(0.82 - np.abs((yy / max(1, height - 1)) - 0.40) * 0.85, 0.0, 1.0)
        sky = _color_array(sky_reflection_color).reshape(1, 1, 3)
        sky_mix = np.clip(sky_lines * sky_reflection_intensity * garden_blend, 0.0, 0.18)
        rgb = rgb * (1.0 - sky_mix[..., None]) + sky * sky_mix[..., None]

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


def apply_warm_wing_accent(
    frame: Image.Image,
    t: float,
    enabled: bool,
    warm_phase: float,
    warm_palette: tuple[Color, ...],
    warm_intensity: float,
    warm_alpha: float,
    wing_warm_highlight_blend: float,
) -> Image.Image:
    if not enabled or warm_phase <= 0 or warm_intensity <= 0 or warm_alpha <= 0 or wing_warm_highlight_blend <= 0:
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
    glint = (
        0.55
        + 0.25 * np.sin(x * 0.16 - y * 0.08 + t * 1.8)
        + 0.20 * np.sin(x * 0.045 + y * 0.12 - t * 1.2 + 1.1)
    )
    glint = np.clip((glint - 0.66) / 0.34, 0.0, 1.0)
    warm_rgb = _warm_rgb_from_palette(glint, warm_palette)
    warm_mask = np.clip(
        glint * masks.wing * (1.0 - masks.body) * (1.0 - masks.edge * 0.45) * alpha,
        0.0,
        1.0,
    )
    mix = np.clip(
        warm_mask * warm_phase * warm_intensity * warm_alpha * wing_warm_highlight_blend,
        0.0,
        0.12,
    )
    rgba[..., :3] = np.clip(rgba[..., :3] * (1.0 - mix[..., None]) + warm_rgb * mix[..., None], 0, 255)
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


def _mercury_field(
    size: tuple[int, int],
    t: float,
    smoothness: float,
    flow_speed: float,
    distortion_strength: float,
) -> tuple[np.ndarray, np.ndarray, np.ndarray, RenderGrid]:
    width, height = size
    grid = _render_grid(height, width)
    x = grid.xx.astype(np.float32)
    y = grid.yy.astype(np.float32)

    speed = t * flow_speed
    distortion = distortion_strength * (
        0.58 * np.sin(y * 0.035 + speed * 5.2)
        + 0.42 * np.sin((x + y) * 0.022 - speed * 3.8 + 1.1)
    )
    broad = (
        0.44 * np.sin(x * 0.038 + y * 0.020 + distortion + speed * 7.0)
        + 0.34 * np.sin(x * 0.018 - y * 0.046 - distortion * 0.62 - speed * 4.8)
        + 0.22 * np.sin((x - y) * 0.024 + distortion * 0.38 + speed * 3.1 + 2.0)
    )
    mirror = np.clip(0.5 + broad * 0.5, 0.0, 1.0)
    smooth = max(0.05, min(1.0, smoothness))
    mirror = mirror * smooth + (0.5 + 0.5 * np.sin(x * 0.012 + y * 0.017 + speed * 2.0)) * (1.0 - smooth)

    gy, gx = np.gradient(mirror)
    slope = np.sqrt(gx * gx + gy * gy)
    specular = np.exp(-((slope - 0.012) ** 2) / max(0.00018, 0.0014 * (1.0 - smooth + 0.25)))
    specular *= 0.55 + 0.45 * np.sin(x * 0.027 + y * 0.014 + speed * 5.5)
    specular = np.clip(specular, 0.0, 1.0)

    reflection_band = np.clip(
        0.50
        + 0.28 * np.sin(x * 0.026 - y * 0.018 + speed * 4.2)
        + 0.22 * np.sin(y * 0.035 + speed * 2.8 + 1.6),
        0.0,
        1.0,
    )
    return mirror.astype(np.float32), specular.astype(np.float32), reflection_band.astype(np.float32), grid


def apply_mercury_mirror_overlay(
    frame: Image.Image,
    t: float,
    enabled: bool,
    mercury_visibility: float,
    mercury_to_marble: float,
    marble_to_mercury: float,
    base_color: Color,
    highlight_color: Color,
    shadow_color: Color,
    reflection_color: Color,
    intensity: float,
    alpha: float,
    smoothness: float,
    flow_speed: float,
    distortion_strength: float,
    specular_strength: float,
    mercury_to_marble_blend: float,
) -> Image.Image:
    if not enabled or mercury_visibility <= 0 or alpha <= 0 or intensity <= 0:
        return frame

    base = frame.convert("RGBA")
    mirror, specular, reflection_band, grid = _mercury_field(
        base.size,
        t=t,
        smoothness=smoothness,
        flow_speed=flow_speed,
        distortion_strength=distortion_strength,
    )

    cx = np.abs(grid.u - 0.5)
    cy = np.abs(grid.v - 0.52)
    liquid_pool = np.clip(1.0 - 1.16 * cx - 0.72 * cy, 0.0, 1.0)
    liquid_pool = _smoothstep_array(liquid_pool)

    transition = np.clip(mercury_to_marble * mercury_to_marble_blend, 0.0, 1.0)
    return_gloss = np.clip(marble_to_mercury, 0.0, 1.0)
    mirror_mass = np.clip(liquid_pool * (1.0 - transition * 0.35 + return_gloss * 0.18), 0.0, 1.0)

    shadow = _color_array(shadow_color)
    base_metal = _color_array(base_color)
    highlight = _color_array(highlight_color)
    reflection = _color_array(reflection_color)

    metal = shadow * (1.0 - mirror[..., None]) + base_metal * mirror[..., None]
    metal = metal * (1.0 - reflection_band[..., None] * 0.24) + reflection * (reflection_band[..., None] * 0.24)
    spec = np.clip(specular * specular_strength * (1.0 - transition * 0.42), 0.0, 1.0)
    metal = metal * (1.0 - spec[..., None]) + highlight * spec[..., None]

    # During mercury->marble, faint vein hints appear inside the liquid mirror
    # so the metal surface visually loosens before the marble layer takes over.
    vein = np.clip(
        0.5 + 0.5 * np.sin(grid.xx * 0.052 + grid.yy * 0.033 + t * flow_speed * 8.0 + mirror * 2.6),
        0.0,
        1.0,
    )
    vein = np.clip((vein - 0.66) / 0.34, 0.0, 1.0) * transition
    metal = metal * (1.0 - vein[..., None] * 0.18) + highlight * (vein[..., None] * 0.18)

    overlay_alpha = np.clip(mirror_mass * mercury_visibility * alpha * (0.54 + mirror * 0.46), 0.0, 0.82)
    overlay = Image.fromarray(
        np.dstack([np.clip(metal * intensity, 0, 255), overlay_alpha[..., None] * 255.0]).astype(np.uint8),
        "RGBA",
    )
    base.alpha_composite(overlay)
    return base.convert("RGB")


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
    enable_warm_accents: bool = False,
    warm_palette: tuple[Color, ...] = (),
    warm_phase: float = 0.0,
    warm_intensity: float = 0.0,
    warm_alpha: float = 0.0,
    marble_warm_blend: float = 0.0,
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
    if enable_warm_accents and marble_warm_blend > 0 and warm_phase > 0:
        warm_selector = np.clip((marble - 0.72) / 0.28, 0.0, 1.0) * np.clip(thread * 1.35, 0.0, 1.0)
        warm_rgb = _warm_rgb_from_palette(marble, warm_palette)
        warm_mix = np.clip(
            warm_selector * warm_phase * warm_intensity * warm_alpha * marble_warm_blend,
            0.0,
            0.22,
        )
        rgb = rgb * (1.0 - warm_mix[..., None]) + warm_rgb * warm_mix[..., None]
    overlay = Image.fromarray(
        np.dstack([np.clip(rgb * intensity, 0, 255), overlay_alpha[..., None] * 255.0]).astype(np.uint8),
        "RGBA",
    )
    base.alpha_composite(overlay)
    return base.convert("RGB")


def _edge_from_alpha(alpha: np.ndarray) -> np.ndarray:
    left = np.roll(alpha, 1, axis=1)
    right = np.roll(alpha, -1, axis=1)
    up = np.roll(alpha, 1, axis=0)
    down = np.roll(alpha, -1, axis=0)
    return np.clip(
        np.abs(alpha - left) + np.abs(alpha - right) + np.abs(alpha - up) + np.abs(alpha - down),
        0.0,
        1.0,
    )


def _fracture_pattern(
    size: tuple[int, int],
    t: float,
    scale: float,
    line_thickness: float,
    animation_speed: float,
) -> tuple[np.ndarray, np.ndarray, RenderGrid]:
    width, height = size
    grid = _render_grid(height, width)
    x = grid.xx.astype(np.float32)
    y = grid.yy.astype(np.float32)

    speed = t * animation_speed
    scale = max(0.015, scale)
    thickness = max(0.45, line_thickness)
    softness = thickness / 7.5

    warp = (
        0.78 * np.sin((x * 0.027 + y * 0.018) + speed * 4.2)
        + 0.52 * np.sin((x * 0.041 - y * 0.022) - speed * 3.4 + 1.7)
    )
    coord_a = x * scale + y * scale * 0.44 + warp * 0.92 + speed * 7.2
    coord_b = x * scale * -0.58 + y * scale * 0.96 - warp * 0.48 - speed * 5.1
    coord_c = x * scale * 1.28 - y * scale * 0.30 + warp * 0.36 + speed * 3.7

    branch_gate_a = 0.55 + 0.45 * np.sin(y * scale * 2.5 - x * scale * 0.32 + speed * 5.0)
    branch_gate_b = 0.55 + 0.45 * np.sin(x * scale * 2.0 + y * scale * 0.65 - speed * 4.0 + 2.1)
    branch_gate_c = 0.55 + 0.45 * np.sin((x + y) * scale * 1.1 + speed * 3.5 + 0.8)

    line_a = np.exp(-((np.abs(np.sin(coord_a)) / softness) ** 2)) * np.clip(branch_gate_a, 0.18, 1.0)
    line_b = np.exp(-((np.abs(np.sin(coord_b)) / (softness * 0.82)) ** 2)) * np.clip(branch_gate_b - 0.08, 0.0, 1.0)
    line_c = np.exp(-((np.abs(np.sin(coord_c)) / (softness * 0.66)) ** 2)) * np.clip(branch_gate_c - 0.22, 0.0, 1.0)

    # A coarse cellular component keeps the lines readable at 128x128 and stops
    # the pattern from looking like only parallel water streaks.
    cell_x = np.abs(np.sin(x * scale * 0.72 + warp * 0.35 + speed * 2.3))
    cell_y = np.abs(np.sin(y * scale * 0.80 - warp * 0.28 - speed * 1.9))
    cellular = np.exp(-(((cell_x + cell_y) - 0.34) ** 2) / max(0.012, softness * 0.12))

    fracture = np.clip(line_a * 0.78 + line_b * 0.62 + line_c * 0.36 + cellular * 0.32, 0.0, 1.0)
    color_field = np.clip(0.5 + 0.5 * np.sin(coord_a * 1.4 - coord_b * 0.8 + warp + speed * 5.0), 0.0, 1.0)
    return fracture.astype(np.float32), color_field.astype(np.float32), grid


def _fracture_rgb_from_palette(
    color_field: np.ndarray,
    palette: tuple[Color, ...],
) -> np.ndarray:
    colors = tuple(palette) or (
        (78, 245, 255),
        (34, 118, 255),
        (126, 92, 255),
        (226, 70, 216),
        (232, 238, 244),
    )
    cyan = _color_array(colors[0])
    blue = _color_array(colors[min(1, len(colors) - 1)])
    violet = _color_array(colors[min(2, len(colors) - 1)])
    magenta = _color_array(colors[min(3, len(colors) - 1)])
    silver = _color_array(colors[min(4, len(colors) - 1)])

    f = color_field[..., None]
    rgb = cyan * (1.0 - np.clip(f * 1.7, 0.0, 1.0))
    rgb += blue * np.clip(1.0 - np.abs(color_field[..., None] - 0.36) * 3.0, 0.0, 1.0) * 0.82
    rgb += violet * np.clip(1.0 - np.abs(color_field[..., None] - 0.68) * 3.2, 0.0, 1.0) * 0.70
    rgb += magenta * np.clip(1.0 - np.abs(color_field[..., None] - 0.84) * 8.0, 0.0, 1.0) * 0.28
    rgb += silver * np.clip(1.0 - np.abs(color_field[..., None] - 0.52) * 5.5, 0.0, 1.0) * 0.48
    return np.clip(rgb, 0, 255)


def _warm_rgb_from_palette(color_field: np.ndarray, palette: tuple[Color, ...]) -> np.ndarray:
    colors = tuple(palette) or (
        (255, 178, 64),
        (255, 216, 96),
        (255, 126, 58),
        (255, 92, 112),
    )
    amber = _color_array(colors[0])
    gold = _color_array(colors[min(1, len(colors) - 1)])
    orange = _color_array(colors[min(2, len(colors) - 1)])
    coral = _color_array(colors[min(3, len(colors) - 1)])

    f = color_field[..., None]
    rgb = amber * np.clip(1.0 - np.abs(f - 0.30) * 3.8, 0.0, 1.0)
    rgb += gold * np.clip(1.0 - np.abs(f - 0.52) * 4.6, 0.0, 1.0) * 0.82
    rgb += orange * np.clip(1.0 - np.abs(f - 0.72) * 4.2, 0.0, 1.0) * 0.72
    rgb += coral * np.clip(1.0 - np.abs(f - 0.88) * 7.0, 0.0, 1.0) * 0.42
    return np.clip(rgb, 0, 255)


def _chromatic_code_field(
    size: tuple[int, int],
    t: float,
    scale: float,
    cell_scale: float,
    drift_speed: float,
    warp_strength: float,
) -> tuple[np.ndarray, np.ndarray, np.ndarray, RenderGrid]:
    width, height = size
    grid = _render_grid(height, width)
    x = grid.xx.astype(np.float32)
    y = grid.yy.astype(np.float32)
    drift = t * drift_speed

    warp = warp_strength * (
        0.48 * np.sin(y * scale * 1.8 + drift * 6.0)
        + 0.34 * np.sin((x + y) * scale * 1.1 - drift * 4.8 + 1.4)
        + 0.18 * np.sin((x - y) * scale * 0.9 + drift * 3.1 + 2.2)
    )
    flow = (
        0.38 * np.sin(x * scale + y * scale * 0.62 + warp + drift * 7.2)
        + 0.32 * np.sin(x * scale * -0.56 + y * scale * 1.12 - warp * 0.62 - drift * 5.4)
        + 0.30 * np.sin((x + y) * scale * 0.45 + warp * 0.44 + drift * 3.6)
    )
    color_field = np.clip(0.5 + flow * 0.5, 0.0, 1.0)

    cell_a = np.sin(x * cell_scale + warp * 0.52 + drift * 4.2)
    cell_b = np.sin(y * cell_scale * 0.86 - warp * 0.36 - drift * 3.1 + 1.2)
    cell_c = np.sin((x - y) * cell_scale * 0.48 + warp * 0.24 + drift * 2.4)
    cell_value = np.clip(0.5 + 0.30 * cell_a + 0.24 * cell_b + 0.18 * cell_c + 0.22 * flow, 0.0, 1.0)

    broad_regions = _smoothstep_array(np.clip((cell_value - 0.24) / 0.62, 0.0, 1.0))
    boundary = (
        np.exp(-((np.abs(cell_a) / 0.22) ** 2)) * 0.44
        + np.exp(-((np.abs(cell_b) / 0.20) ** 2)) * 0.36
        + np.exp(-((np.abs(cell_c) / 0.18) ** 2)) * 0.24
    )
    boundary *= 0.65 + 0.35 * _smoothstep_array(color_field)
    return broad_regions.astype(np.float32), np.clip(boundary, 0.0, 1.0).astype(np.float32), color_field.astype(np.float32), grid


def _chromatic_rgb_from_palette(color_field: np.ndarray, palette: tuple[Color, ...]) -> np.ndarray:
    colors = tuple(palette) or (
        (44, 235, 255),
        (22, 104, 255),
        (118, 80, 255),
        (224, 232, 240),
        (208, 64, 216),
    )
    cyan = _color_array(colors[0])
    blue = _color_array(colors[min(1, len(colors) - 1)])
    violet = _color_array(colors[min(2, len(colors) - 1)])
    silver = _color_array(colors[min(3, len(colors) - 1)])
    magenta = _color_array(colors[min(4, len(colors) - 1)])

    f = color_field[..., None]
    rgb = cyan * np.clip(1.0 - np.abs(f - 0.18) * 4.2, 0.0, 1.0)
    rgb += blue * np.clip(1.0 - np.abs(f - 0.42) * 3.4, 0.0, 1.0) * 0.92
    rgb += violet * np.clip(1.0 - np.abs(f - 0.66) * 3.2, 0.0, 1.0) * 0.82
    rgb += silver * np.clip(1.0 - np.abs(f - 0.54) * 5.8, 0.0, 1.0) * 0.50
    rgb += magenta * np.clip(1.0 - np.abs(f - 0.86) * 8.5, 0.0, 1.0) * 0.28
    return np.clip(rgb, 0, 255)


def apply_chromatic_code_marble_overlay(
    frame: Image.Image,
    butterfly_alpha: Image.Image,
    t: float,
    enabled: bool,
    phase_strength: float,
    attraction: float,
    intensity: float,
    alpha: float,
    scale: float,
    cell_scale: float,
    drift_speed: float,
    warp_strength: float,
    color_palette: tuple[Color, ...],
    warm_palette: tuple[Color, ...],
    warm_accent_blend: float,
    edge_blend: float,
    attraction_to_butterfly: float,
    enable_warm_accents: bool,
    enable_magenta_accent: bool = False,
    magenta_color: Color = (255, 24, 235),
    magenta_boost: float = 1.0,
    magenta_blend: float = 0.0,
    magenta_phase: float = 0.0,
    prism_flash: float = 0.0,
    prism_refraction_boost: float = 0.0,
) -> Image.Image:
    if not enabled or phase_strength <= 0 or intensity <= 0 or alpha <= 0:
        return frame

    base = frame.convert("RGB")
    base_rgb = np.asarray(base).astype(np.float32)
    regions, boundary, color_field, grid = _chromatic_code_field(
        base.size,
        t=t,
        scale=scale,
        cell_scale=cell_scale,
        drift_speed=drift_speed,
        warp_strength=warp_strength,
    )
    butterfly = np.asarray(butterfly_alpha.resize(base.size).convert("L")).astype(np.float32) / 255.0
    butterfly_edge = _edge_from_alpha(butterfly)
    cx = np.abs(grid.u - 0.5)
    cy = np.abs(grid.v - 0.52)
    central_pool = _smoothstep_array(np.clip(1.0 - 1.34 * cx - 0.76 * cy, 0.0, 1.0))

    pull = np.clip(attraction * attraction_to_butterfly, 0.0, 1.0)
    mask = np.clip(
        central_pool * (1.0 - pull) * 0.92
        + butterfly * pull
        + butterfly_edge * edge_blend * (0.35 + 0.65 * pull),
        0.0,
        1.0,
    )

    color_rgb = _chromatic_rgb_from_palette(color_field, color_palette)
    if enable_warm_accents and warm_accent_blend > 0:
        warm_selector = np.clip((color_field - 0.70) / 0.30, 0.0, 1.0)
        warm_selector *= 0.45 + 0.55 * boundary
        warm_rgb = _warm_rgb_from_palette(color_field, warm_palette)
        warm_mix = np.clip(warm_selector * warm_accent_blend, 0.0, 0.26)
        color_rgb = color_rgb * (1.0 - warm_mix[..., None]) + warm_rgb * warm_mix[..., None]

    if enable_magenta_accent and magenta_blend > 0 and magenta_boost > 0 and magenta_phase > 0:
        magenta_selector = np.clip(1.0 - np.abs(color_field - 0.84) * 4.2, 0.0, 1.0)
        magenta_selector *= 0.40 + 0.60 * np.clip(boundary + regions * 0.35, 0.0, 1.0)
        magenta_rgb = _color_array(magenta_color)
        magenta_mix = np.clip(
            magenta_selector * magenta_phase * magenta_blend * magenta_boost,
            0.0,
            0.48,
        )
        color_rgb = color_rgb * (1.0 - magenta_mix[..., None]) + magenta_rgb * magenta_mix[..., None]

    flash_gain = 1.0 + np.clip(prism_flash, 0.0, 1.0) * prism_refraction_boost
    region_alpha = np.clip((regions * 0.76 + boundary * edge_blend) * mask * phase_strength * alpha * flash_gain, 0.0, 0.72)
    screen = 255.0 - (255.0 - base_rgb) * (255.0 - color_rgb * intensity) / 255.0
    blended = base_rgb * (1.0 - region_alpha[..., None]) + screen * region_alpha[..., None]
    return Image.fromarray(np.clip(blended, 0, 255).astype(np.uint8), "RGB")


def apply_prism_fracture_overlay(
    frame: Image.Image,
    butterfly_alpha: Image.Image,
    t: float,
    enabled: bool,
    fracture_visibility: float,
    fracture_emergence: float,
    fracture_dissolution: float,
    intensity: float,
    alpha: float,
    line_thickness: float,
    scale: float,
    color_palette: tuple[Color, ...],
    emergence_boost: float,
    dissolution_boost: float,
    visible_decay: float,
    attraction_to_butterfly: float,
    animation_speed: float,
    blend_mode: str,
    edge_bias: float,
    enable_warm_accents: bool = False,
    warm_palette: tuple[Color, ...] = (),
    warm_intensity: float = 0.0,
    warm_alpha: float = 0.0,
    fracture_warm_blend: float = 0.0,
    warm_in_emergence: float = 1.0,
    warm_in_visible: float = 0.1,
    warm_in_dissolution: float = 1.0,
    enable_magenta_accent: bool = False,
    magenta_color: Color = (255, 24, 235),
    magenta_boost: float = 1.0,
    fracture_magenta_blend: float = 0.0,
    magenta_in_visible: float = 0.06,
    magenta_in_transition: float = 1.0,
    prism_flash: float = 0.0,
    prism_refraction_boost: float = 0.0,
) -> Image.Image:
    if not enabled or fracture_visibility <= 0 or alpha <= 0 or intensity <= 0:
        return frame

    base = frame.convert("RGBA")
    base_rgb = np.asarray(base.convert("RGB")).astype(np.float32)
    fracture, color_field, grid = _fracture_pattern(
        base.size,
        t=t,
        scale=scale,
        line_thickness=line_thickness,
        animation_speed=animation_speed,
    )

    butterfly = np.asarray(butterfly_alpha.resize(base.size).convert("L")).astype(np.float32) / 255.0
    butterfly_edge = _edge_from_alpha(butterfly)
    cx = np.abs(grid.u - 0.5)
    cy = np.abs(grid.v - 0.52)
    central_pool = np.clip(1.0 - 1.42 * cx - 0.78 * cy, 0.0, 1.0)

    attraction = np.clip(attraction_to_butterfly, 0.0, 1.0)
    phase_boost = (
        1.0
        + emergence_boost * np.clip(fracture_emergence, 0.0, 1.0)
        + dissolution_boost * np.clip(fracture_dissolution, 0.0, 1.0)
    )
    visible_rest = max(0.0, visible_decay) * butterfly * (1.0 - max(fracture_emergence, fracture_dissolution))
    silhouette_bias = np.clip(
        central_pool * (1.0 - attraction) * 0.75
        + butterfly * attraction * 0.80
        + butterfly_edge * edge_bias
        + visible_rest,
        0.0,
        1.0,
    )
    mask = np.clip(silhouette_bias * fracture_visibility * phase_boost, 0.0, 1.0)
    flash_gain = 1.0 + np.clip(prism_flash, 0.0, 1.0) * prism_refraction_boost
    overlay_alpha = np.clip(fracture * mask * alpha * flash_gain, 0.0, 0.86)
    rgb = _fracture_rgb_from_palette(color_field, color_palette)
    if enable_warm_accents and fracture_warm_blend > 0 and warm_intensity > 0 and warm_alpha > 0:
        transition_warm = (
            np.clip(fracture_emergence, 0.0, 1.0) * warm_in_emergence
            + np.clip(fracture_dissolution, 0.0, 1.0) * warm_in_dissolution
        )
        visible_warm = max(0.0, 1.0 - max(fracture_emergence, fracture_dissolution)) * warm_in_visible * fracture_visibility
        warm_phase = np.clip(transition_warm + visible_warm, 0.0, 1.0)
        warm_selector = np.clip((color_field - 0.64) / 0.36, 0.0, 1.0)
        warm_selector *= 0.55 + 0.45 * np.sin(grid.xx * scale * 2.4 - grid.yy * scale * 1.1 + t * animation_speed * 7.0)
        warm_selector = np.clip(warm_selector, 0.0, 1.0)
        warm_rgb = _warm_rgb_from_palette(color_field, warm_palette)
        warm_mix = np.clip(
            warm_selector * warm_phase * warm_intensity * warm_alpha * fracture_warm_blend,
            0.0,
            0.36,
        )
        rgb = rgb * (1.0 - warm_mix[..., None]) + warm_rgb * warm_mix[..., None]

    if enable_magenta_accent and fracture_magenta_blend > 0 and magenta_boost > 0:
        transition_magenta = max(fracture_emergence, fracture_dissolution) * magenta_in_transition
        visible_magenta = max(0.0, 1.0 - max(fracture_emergence, fracture_dissolution)) * fracture_visibility * magenta_in_visible
        magenta_phase = np.clip(transition_magenta + visible_magenta + prism_flash * 0.85, 0.0, 1.0)
        magenta_selector = np.clip(1.0 - np.abs(color_field - 0.86) * 5.0, 0.0, 1.0)
        magenta_selector *= 0.45 + 0.55 * fracture
        magenta_rgb = _color_array(magenta_color)
        magenta_mix = np.clip(
            magenta_selector * magenta_phase * fracture_magenta_blend * magenta_boost,
            0.0,
            0.52,
        )
        rgb = rgb * (1.0 - magenta_mix[..., None]) + magenta_rgb * magenta_mix[..., None]
    rgb *= intensity

    mode = blend_mode.lower()
    if mode == "add":
        blended = np.clip(base_rgb + rgb * overlay_alpha[..., None], 0, 255)
    elif mode == "lighten":
        blended = np.maximum(base_rgb, rgb)
        blended = base_rgb * (1.0 - overlay_alpha[..., None]) + blended * overlay_alpha[..., None]
    else:
        screen = 255.0 - (255.0 - base_rgb) * (255.0 - rgb) / 255.0
        blended = base_rgb * (1.0 - overlay_alpha[..., None]) + screen * overlay_alpha[..., None]

    return Image.fromarray(np.clip(blended, 0, 255).astype(np.uint8), "RGB")


def apply_prism_flash_overlay(
    frame: Image.Image,
    butterfly_alpha: Image.Image,
    t: float,
    enabled: bool,
    prism_flash: float,
    intensity: float,
    alpha: float,
    color: Color,
    width: float,
    fade_speed: float,
) -> Image.Image:
    if not enabled or prism_flash <= 0 or intensity <= 0 or alpha <= 0:
        return frame

    base = frame.convert("RGB")
    base_rgb = np.asarray(base).astype(np.float32)
    h, w = base_rgb.shape[:2]
    grid = _render_grid(h, w)
    butterfly = np.asarray(butterfly_alpha.resize(base.size).convert("L")).astype(np.float32) / 255.0

    diagonal = grid.u * 0.82 + grid.v * 0.38
    center = 0.28 + 0.18 * math.sin(t * fade_speed + 0.7)
    band_width = max(0.035, width)
    band = np.exp(-((diagonal - center) ** 2) / (2.0 * band_width ** 2))
    side_lobe = np.exp(-((diagonal - center - band_width * 1.15) ** 2) / (2.0 * (band_width * 0.55) ** 2)) * 0.38
    shimmer = 0.70 + 0.30 * np.sin(grid.xx * 0.12 - grid.yy * 0.05 + t * 3.4)
    mask = np.clip((band + side_lobe) * shimmer * (0.35 + 0.65 * butterfly), 0.0, 1.0)

    flash_alpha = np.clip(mask * prism_flash * alpha, 0.0, 0.74)
    flash_rgb = _color_array(color) * intensity
    screen = 255.0 - (255.0 - base_rgb) * (255.0 - flash_rgb) / 255.0
    blended = base_rgb * (1.0 - flash_alpha[..., None]) + screen * flash_alpha[..., None]
    return Image.fromarray(np.clip(blended, 0, 255).astype(np.uint8), "RGB")


def _shift_rgb_and_mask(rgb: np.ndarray, mask: np.ndarray, dx: int, dy: int) -> tuple[np.ndarray, np.ndarray]:
    h, w = mask.shape
    shifted_rgb = np.zeros_like(rgb)
    shifted_mask = np.zeros_like(mask)

    src_x0 = max(0, -dx)
    src_x1 = min(w, w - dx)
    src_y0 = max(0, -dy)
    src_y1 = min(h, h - dy)
    dst_x0 = max(0, dx)
    dst_x1 = min(w, w + dx)
    dst_y0 = max(0, dy)
    dst_y1 = min(h, h + dy)

    if src_x1 <= src_x0 or src_y1 <= src_y0:
        return shifted_rgb, shifted_mask

    shifted_rgb[dst_y0:dst_y1, dst_x0:dst_x1] = rgb[src_y0:src_y1, src_x0:src_x1]
    shifted_mask[dst_y0:dst_y1, dst_x0:dst_x1] = mask[src_y0:src_y1, src_x0:src_x1]
    return shifted_rgb, shifted_mask


def _rotate_shard_rgb_and_mask(
    rgb: np.ndarray,
    mask: np.ndarray,
    angle_degrees: float,
    center_x: float,
    center_y: float,
) -> tuple[np.ndarray, np.ndarray]:
    alpha = np.clip(mask * 255.0, 0, 255).astype(np.uint8)
    rgba = np.dstack([np.clip(rgb, 0, 255).astype(np.uint8), alpha])
    piece = Image.fromarray(rgba, "RGBA")
    rotated = piece.rotate(
        angle_degrees,
        resample=Image.Resampling.BICUBIC,
        center=(float(center_x), float(center_y)),
        fillcolor=(0, 0, 0, 0),
    )
    rotated_rgba = np.asarray(rotated).astype(np.float32)
    return rotated_rgba[..., :3], rotated_rgba[..., 3] / 255.0


def apply_shatter_transition(
    frame: Image.Image,
    t: float,
    enabled: bool,
    shatter_hit: float,
    shatter_amount: float,
    shatter_decay: float,
    offset_pixels: float,
    gap_width: float,
    edge_glow: float,
    prism_color_blend: float,
    hit_flash: float,
    jitter_pixels: float,
    darken: float,
    leak_alpha: float,
    leak_intensity: float,
    leak_spread: float,
    crack_erosion: float,
    crack_spread_pixels: float,
    asymmetry: float,
    branch_split: float,
    uneven_offset: float,
    radial_burst: float,
    glass_hardness: float,
    impact_ring: float,
    bevel_shadow: float,
    spiderweb_intensity: float,
    web_ring_spacing: float,
    web_irregularity: float,
    web_lopsidedness: float,
    web_missing_arcs: float,
    frame_exit_drift: float,
    fragment_tumble: float,
    outer_crack_thickness: float,
    center_micro_cracks: float,
    crack_residue_after_exit: float,
) -> Image.Image:
    if not enabled or max(shatter_hit, shatter_amount, shatter_decay) <= 0:
        return frame

    base = frame.convert("RGB")
    rgb = np.asarray(base).astype(np.float32)
    h, w = rgb.shape[:2]
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)

    amount = np.clip(shatter_amount, 0.0, 1.0)
    hit = np.clip(shatter_hit, 0.0, 1.0)
    decay = np.clip(shatter_decay, 0.0, 1.0)
    asym = np.clip(asymmetry, 0.0, 1.0)
    branch = np.clip(branch_split, 0.0, 1.0)
    uneven = np.clip(uneven_offset, 0.0, 1.0)
    radial = np.clip(radial_burst, 0.0, 1.0)
    hard = np.clip(glass_hardness, 0.0, 1.0)
    ring_strength = np.clip(impact_ring, 0.0, 1.0)
    bevel_strength = np.clip(bevel_shadow, 0.0, 1.0)
    web_strength = np.clip(spiderweb_intensity, 0.0, 1.0)
    web_irregular = np.clip(web_irregularity, 0.0, 1.0)
    web_lopsided = np.clip(web_lopsidedness, 0.0, 1.0)
    web_missing = np.clip(web_missing_arcs, 0.0, 1.0)
    exit_drift = max(0.0, frame_exit_drift)
    tumble = max(0.0, fragment_tumble)
    outer_thickness = max(0.0, outer_crack_thickness)
    micro_cracks = np.clip(center_micro_cracks, 0.0, 1.0)
    crack_residue = np.clip(crack_residue_after_exit, 0.0, 1.0)

    center_x = w * (0.45 + 0.075 * asym)
    center_y = h * (0.57 - 0.095 * asym)
    rel_x = xx - center_x
    rel_y = yy - center_y
    radius = np.sqrt(rel_x * rel_x + rel_y * rel_y)
    angle = np.arctan2(rel_y, rel_x)
    angle_warp = angle
    angle_warp += (1.0 - hard * 0.72) * radial * (
        0.16 * np.sin(radius * 0.075 + 0.72) + 0.10 * np.sin(radius * 0.15 + 1.4)
    )
    angle_warp += asym * (0.05 - 0.025 * hard) * np.sin(angle * 3.0 + radius * 0.045 + 0.8)
    angle_warp = (angle_warp + math.pi) % math.tau - math.pi

    boundaries = np.array(
        [-math.pi, -2.74, -1.96, -1.18, -0.33, 0.28, 1.17, 1.92, 2.66, math.pi],
        dtype=np.float32,
    )
    labels = np.digitize(angle_warp, boundaries[1:-1]).astype(np.uint8)
    labels[(labels == 1) & (radius > w * (0.19 + 0.05 * branch)) & (angle_warp > -1.52)] = 8
    labels[(labels == 5) & (radius > w * (0.24 - 0.04 * branch)) & (angle_warp < 1.12)] = 9
    masks = tuple((labels == label).astype(np.float32) for label in range(11))

    jitter = hit * jitter_pixels
    offsets = (
        (-1.18 - 0.25 * uneven, -0.20, -1.9, 0.55),
        (-0.74, -0.88 - 0.32 * uneven, 2.7, 1.45),
        (0.06 + 0.18 * uneven, -1.22, -3.2, 0.88),
        (0.86 + 0.52 * uneven, -0.62, 2.1, 1.95),
        (1.26 + 0.72 * uneven, 0.18, -2.5, 1.18),
        (0.48, 0.94 + 0.52 * uneven, 3.4, 2.25),
        (-0.28 - 0.24 * uneven, 1.18 + 0.36 * uneven, -2.2, 0.72),
        (-0.92 - 0.34 * uneven, 0.54, 1.6, 1.65),
        (-0.20 + 0.18 * uneven, -1.68 - 0.32 * uneven, 4.1, 2.60),
        (0.86 + 0.54 * uneven, 1.42 + 0.22 * uneven, -3.7, 0.96),
        (-1.35 - 0.20 * uneven, -1.06, 2.4, 1.82),
    )
    out = rgb * max(0.0, 1.0 - darken * amount)
    coverage = np.zeros((h, w), dtype=np.float32)
    late_exit = amount * np.clip((1.0 - decay - 0.12) / 0.88, 0.0, 1.0) ** 1.55
    shard_drift = amount * (1.0 + 0.35 * (1.0 - decay))
    displacement = offset_pixels * shard_drift

    for index, (mask, (ox, oy, rotation, exit_weight)) in enumerate(zip(masks, offsets)):
        tremor_x = math.sin(t * 33.0 + index * 1.7) * jitter
        tremor_y = math.cos(t * 29.0 + index * 1.3) * jitter
        exit_boost = 1.0 + exit_drift * late_exit * exit_weight
        dx = int(round(ox * displacement * exit_boost + tremor_x))
        dy = int(round(oy * displacement * exit_boost + tremor_y))
        rotated_rgb, rotated_mask = _rotate_shard_rgb_and_mask(
            rgb,
            mask,
            angle_degrees=rotation * shard_drift * hard * (1.0 + tumble * late_exit * exit_weight),
            center_x=center_x,
            center_y=center_y,
        )
        shifted_rgb, shifted_mask = _shift_rgb_and_mask(rotated_rgb, rotated_mask, dx, dy)
        m = shifted_mask[..., None]
        out = out * (1.0 - m) + shifted_rgb * m
        coverage = np.maximum(coverage, shifted_mask)

    gap = np.clip((1.0 - coverage) * amount, 0.0, 1.0)
    out *= (1.0 - gap[..., None] * 0.34)

    line_width = max(0.4, gap_width)
    spread_progress = amount * (1.0 - 0.35 * decay + 0.25 * hit)
    spread_width = line_width + max(0.0, crack_spread_pixels) * spread_progress
    crack_overlay_life = np.clip(0.18 + 0.82 * decay + hit * 0.55, 0.0, 1.0)
    crack_overlay_life *= crack_residue + (1.0 - crack_residue) * ((1.0 - late_exit) ** 2.25)
    radius_norm = np.clip(radius / max(1.0, w * 0.58), 0.0, 1.0)
    crack_width_field = np.maximum(
        0.28,
        spread_width * (0.24 + outer_thickness * 0.72 * (radius_norm ** 1.32)),
    )
    micro_width = max(0.22, spread_width * 0.22)
    main_ray_dist = np.full((h, w), w + h, dtype=np.float32)
    main_ray_profile = np.zeros((h, w), dtype=np.float32)
    ray_lengths = (0.78, 0.42, 0.62, 0.36, 0.70, 0.48, 0.83)
    for index, ray_angle in enumerate(boundaries[1:-1]):
        brittle_kink = hard * (
            0.032 * np.sign(np.sin(radius * 0.092 + index * 1.7))
            + 0.018 * np.sign(np.sin(radius * 0.181 + index * 2.3 + 0.4))
        )
        warped_ray = ray_angle + brittle_kink + (1.0 - hard * 0.65) * radial * 0.075 * np.sin(
            radius * 0.055 + index * 1.23
        )
        diff = np.arctan2(np.sin(angle - warped_ray), np.cos(angle - warped_ray))
        ray_dist = np.abs(np.sin(diff)) * radius
        ray_length = w * (0.28 + 0.48 * ray_lengths[index % len(ray_lengths)])
        ray_gate = np.clip((ray_length - radius) / max(1.0, w * (0.055 + 0.055 * (1.0 - hard))), 0.0, 1.0)
        local_width = np.maximum(0.35, crack_width_field * (0.72 + 0.28 * (1.0 - hard)))
        ray_core = np.exp(-((ray_dist / local_width) ** 2)) * ray_gate
        main_ray_profile = np.maximum(main_ray_profile, ray_core)
        main_ray_dist = np.minimum(main_ray_dist, ray_dist)
    branch_ray_dist = np.full((h, w), w + h, dtype=np.float32)
    branch_ray_profile = np.zeros((h, w), dtype=np.float32)
    for index, ray_angle in enumerate((-2.92, -1.23, 0.93, 2.62)):
        brittle_kink = hard * 0.026 * np.sign(np.sin(radius * 0.13 + index * 2.1 + 1.1))
        warped_ray = ray_angle + brittle_kink + (1.0 - hard * 0.55) * radial * 0.10 * np.sin(
            radius * 0.047 + index * 1.7
        )
        diff = np.arctan2(np.sin(angle - warped_ray), np.cos(angle - warped_ray))
        ray_dist = np.abs(np.sin(diff)) * radius
        ray_start = w * (0.12 + 0.04 * index)
        ray_end = w * (0.36 + 0.10 * ((index * 3) % 4))
        ray_gate = np.clip((radius - ray_start) / max(1.0, w * 0.06), 0.0, 1.0)
        ray_gate *= np.clip((ray_end - radius) / max(1.0, w * 0.08), 0.0, 1.0)
        local_width = np.maximum(0.30, crack_width_field * 0.55)
        ray_core = np.exp(-((ray_dist / local_width) ** 2)) * ray_gate
        branch_ray_profile = np.maximum(branch_ray_profile, ray_core)
        branch_ray_dist = np.minimum(branch_ray_dist, ray_dist)
    micro_ray_dist = np.full((h, w), w + h, dtype=np.float32)
    micro_ray_profile = np.zeros((h, w), dtype=np.float32)
    micro_angles = (
        -3.02,
        -2.88,
        -2.42,
        -2.04,
        -1.72,
        -1.58,
        -1.02,
        -0.72,
        -0.39,
        -0.18,
        0.16,
        0.43,
        0.61,
        0.98,
        1.27,
        1.43,
        1.88,
        2.13,
        2.31,
        2.76,
    )
    for index, ray_angle in enumerate(micro_angles):
        kink = 0.045 * np.sign(np.sin(radius * 0.23 + index * 1.37))
        diff = np.arctan2(np.sin(angle - ray_angle - kink), np.cos(angle - ray_angle - kink))
        ray_dist = np.abs(np.sin(diff)) * radius
        ray_end = w * (0.115 + 0.090 * ((index * 5) % 7) / 6.0)
        ray_start = w * (0.010 + 0.012 * (index % 3))
        ray_gate = np.clip((radius - ray_start) / max(1.0, w * 0.025), 0.0, 1.0)
        ray_gate *= np.clip((ray_end - radius) / max(1.0, w * 0.045), 0.0, 1.0)
        ray_gate *= np.clip(0.55 + 0.45 * np.sin(index * 1.9 + angle * 2.7), 0.0, 1.0)
        ray_core = np.exp(-((ray_dist / micro_width) ** 2)) * ray_gate * micro_cracks
        micro_ray_profile = np.maximum(micro_ray_profile, ray_core)
        micro_ray_dist = np.minimum(micro_ray_dist, ray_dist + (1.0 - ray_gate) * (w + h))
    web_profile = np.zeros((h, w), dtype=np.float32)
    web_dist = np.full((h, w), w + h, dtype=np.float32)
    ring_spacing = max(4.0, web_ring_spacing)
    ring_width = np.maximum(0.28, spread_width * (0.16 + outer_thickness * 0.32 * (radius_norm ** 1.18)))
    lopsided_radius = radius * (
        1.0
        + web_lopsided * (0.19 * np.sin(angle - 0.72) + 0.11 * np.sin(angle * 2.0 + 1.65))
    )
    lopsided_radius += web_lopsided * (rel_x * 0.08 - rel_y * 0.05)
    ring_radii = (
        ring_spacing * 0.72,
        ring_spacing * 1.54,
        ring_spacing * 2.28,
        ring_spacing * 3.88,
        ring_spacing * 5.42,
    )
    for index, ring_radius in enumerate(ring_radii):
        warped_radius = ring_radius
        warped_radius += web_irregular * (
            (1.8 + index * 0.42) * np.sin(angle * (2.0 + index % 3) + index * 1.1)
            + (1.1 + index * 0.28) * np.sin(angle * (5.0 + index % 2) - index * 0.7)
        )
        ring_dist = np.abs(lopsided_radius - warped_radius)
        arc_noise = (
            0.42 * np.sin(angle * (2.0 + index * 0.7) + index * 0.8)
            + 0.35 * np.sin(angle * (5.0 + index % 4) - index * 1.3)
            + 0.23 * np.sin(lopsided_radius * 0.071 + angle * 1.4 + index * 2.0)
        )
        arc_gate = np.clip((arc_noise + 0.74 - web_missing * 0.36) / (1.02 - web_missing * 0.28), 0.0, 1.0)
        broken_sector = 0.5 + 0.5 * np.sin(angle * (1.15 + index * 0.21) + index * 2.4)
        broken_sector *= 0.5 + 0.5 * np.sin(angle * (3.8 + index * 0.4) - index * 1.6)
        arc_gate *= np.clip((broken_sector + 0.34 - web_missing * 0.48) / 0.52, 0.0, 1.0)
        arc_gate *= np.clip((radius - ring_spacing * 0.48) / max(1.0, ring_spacing * 0.62), 0.0, 1.0)
        arc_gate *= np.clip((w * (0.50 + 0.16 * np.sin(index * 1.7)) - radius) / max(1.0, w * 0.20), 0.0, 1.0)
        ring_core = np.exp(-((ring_dist / ring_width) ** 2)) * arc_gate
        web_profile = np.maximum(web_profile, ring_core)
        web_dist = np.minimum(web_dist, ring_dist + (1.0 - arc_gate) * (w + h))
    center_burst = np.exp(-((radius / max(1.0, spread_width * (2.1 + radial))) ** 2))
    dist_v = main_ray_dist
    dist_h = branch_ray_dist
    erosion_noise = (
        0.36 * np.sin(xx * 0.17 + yy * 0.06 + 3.1)
        + 0.34 * np.sin(xx * -0.09 + yy * 0.19 + 1.3)
        + 0.30 * np.sin((xx + yy) * 0.08 + 2.1)
    )
    erosion_noise = np.clip((erosion_noise + 1.0) * 0.5, 0.0, 1.0)
    web_crack = web_profile * web_strength * (0.68 + 0.32 * hard)
    crack_core = np.maximum(main_ray_profile, branch_ray_profile * (0.35 + 0.65 * branch))
    crack_core = np.maximum(crack_core, micro_ray_profile * (0.72 + 0.28 * hit))
    crack_core = np.maximum(crack_core, web_crack)
    crack_core = np.maximum(crack_core, center_burst * (0.72 + 0.28 * hit))
    branch_dist = branch_ray_dist
    crack_branch = branch_ray_profile
    crack_branch *= np.clip(0.55 + 0.45 * np.sin(xx * 0.12 + yy * 0.04 + 1.1), 0.0, 1.0)
    crack_energy = np.clip(amount * (0.12 + 0.88 * decay + hit * 0.85), 0.0, 1.0)
    ragged_edge = np.clip(0.38 + 0.62 * erosion_noise + hit * 0.22, 0.0, 1.0)
    crack = np.clip((crack_core + crack_branch * 0.46) * ragged_edge * crack_energy, 0.0, 1.0)

    dist_to_crack = np.minimum(
        np.minimum(np.minimum(np.minimum(dist_v, dist_h), branch_dist * 0.48), web_dist * (1.25 - 0.35 * hard)),
        micro_ray_dist * 0.56,
    )
    eroded_distance = dist_to_crack - erosion_noise * spread_width * max(0.0, crack_erosion)
    leak_width = max(0.8, leak_spread + crack_spread_pixels * spread_progress * 0.72)
    leak_region = np.exp(-((eroded_distance / leak_width) ** 2))
    leak_region *= np.clip(amount * (0.24 + 0.76 * decay + hit * 0.36), 0.0, 1.0)
    leak_region *= np.clip(0.42 + 0.58 * erosion_noise, 0.0, 1.0)
    leak_region *= np.clip(0.32 + 0.68 * crack_overlay_life, 0.0, 1.0)
    shard_surface = np.clip(
        (main_ray_profile + branch_ray_profile * 0.78) * 0.74
        + micro_ray_profile * micro_cracks * 0.34
        + web_profile * web_strength * 0.52
        + np.exp(-((dist_v / (leak_width * 1.65)) ** 2)) * (0.16 + 0.20 * (1.0 - hard))
        + np.exp(-((dist_h / (leak_width * 1.55)) ** 2)) * (0.10 + 0.16 * (1.0 - hard))
        + crack_branch * 0.36,
        0.0,
        1.0,
    )
    shard_surface *= np.clip(0.35 + 0.65 * np.sin(xx * 0.055 + yy * -0.041 + 2.2) ** 2, 0.0, 1.0)
    leak_region = np.clip(
        leak_region
        + gap * amount * (0.62 + 0.20 * hit) * (0.32 + 0.68 * erosion_noise)
        + shard_surface * amount * (0.28 + 0.58 * decay + hit * 0.22),
        0.0,
        1.0,
    )

    cyan = _color_array((40, 238, 255))
    magenta = _color_array((255, 24, 235))
    violet = _color_array((112, 72, 255))
    electric = _color_array((24, 108, 255))
    white = _color_array((246, 252, 255))
    leak_wave = 0.5 + 0.5 * np.sin(xx * 0.075 - yy * 0.125 + 3.2)
    leak_cell = 0.5 + 0.5 * np.sin(xx * -0.13 + yy * 0.09 + 0.8)
    cool_leak = electric * (1.0 - leak_wave[..., None]) + magenta * leak_wave[..., None]
    cool_leak = cool_leak * (0.62 + 0.38 * leak_cell[..., None]) + violet * (0.38 * (1.0 - leak_cell[..., None]))
    leak_mix = np.clip(leak_region * max(0.0, leak_alpha), 0.0, 0.68)
    leak_rgb = np.clip(cool_leak * max(0.0, leak_intensity) + white * (0.10 + 0.18 * hit), 0.0, 255.0)
    leak_screen = 255.0 - (255.0 - out) * (255.0 - leak_rgb) / 255.0
    out = out * (1.0 - leak_mix[..., None]) + leak_screen * leak_mix[..., None]

    color_wave = 0.5 + 0.5 * np.sin(xx * 0.19 - yy * 0.11 + 1.8)
    prism = cyan * (1.0 - color_wave[..., None]) + magenta * color_wave[..., None]
    prism = prism * prism_color_blend + white * (1.0 - prism_color_blend)
    edge_fragment = 0.5 + 0.5 * np.sin(xx * 0.23 + yy * 0.31 + 3.9)
    edge_fragment = np.clip((edge_fragment - 0.24) / 0.56, 0.0, 1.0)
    edge_mix = np.clip(crack * edge_fragment * crack_overlay_life * edge_glow * (0.32 - 0.12 * spread_progress), 0.0, 0.34)
    out = out * (1.0 - edge_mix[..., None]) + prism * edge_mix[..., None]

    soft_gap = np.clip(
        np.exp(-((eroded_distance / max(0.7, spread_width * 0.78)) ** 2)) * amount * crack_overlay_life,
        0.0,
        1.0,
    )
    out *= (1.0 - soft_gap[..., None] * darken * (0.06 + 0.14 * spread_progress))

    fracture_bevel = np.clip(
        (
            main_ray_profile
            + branch_ray_profile * 0.85
            + micro_ray_profile * micro_cracks * 0.62
            + web_profile * web_strength * 0.72
            + center_burst * 0.72
        )
        * amount
        * crack_overlay_life,
        0.0,
        1.0,
    )
    bevel_side = 0.5 + 0.5 * np.sin(angle * 7.0 + radius * 0.035 + 0.6)
    shadow_mask = np.clip(fracture_bevel * bevel_strength * (0.42 + 0.58 * bevel_side), 0.0, 0.46)
    out *= (1.0 - shadow_mask[..., None] * (0.26 + 0.22 * hard))
    bevel_highlight = np.clip(fracture_bevel * bevel_strength * (1.0 - bevel_side) * (0.30 + 0.48 * hard), 0.0, 0.44)
    silver = _color_array((224, 232, 236))
    highlight_screen = 255.0 - (255.0 - out) * (255.0 - silver) / 255.0
    out = out * (1.0 - bevel_highlight[..., None]) + highlight_screen * bevel_highlight[..., None]

    web_mask = np.clip(web_profile * web_strength * amount * crack_overlay_life * (0.55 + 0.45 * hard), 0.0, 0.62)
    web_shadow = np.clip(web_mask * (0.34 + 0.32 * bevel_side), 0.0, 0.34)
    out *= (1.0 - web_shadow[..., None] * (0.22 + 0.20 * hard))
    web_glint = np.clip(web_mask * (0.28 + 0.38 * (1.0 - bevel_side)), 0.0, 0.42)
    web_silver = _color_array((238, 244, 246))
    web_screen = 255.0 - (255.0 - out) * (255.0 - web_silver) / 255.0
    out = out * (1.0 - web_glint[..., None]) + web_screen * web_glint[..., None]

    impact_radius = spread_width * (2.0 + 1.2 * amount)
    ring = np.exp(-(((radius - impact_radius) / max(1.0, spread_width * 0.42)) ** 2))
    impact_mask = np.clip((ring * 0.65 + center_burst * 0.75) * hit * ring_strength, 0.0, 0.62)
    out *= (1.0 - impact_mask[..., None] * (0.22 + 0.22 * hard))

    flash = np.clip(hit * hit_flash, 0.0, 1.0)
    if flash > 0:
        flash_band = np.exp(-(((xx - center_x) * 0.68 + (yy - center_y) * 0.42) ** 2) / (2.0 * (w * 0.10) ** 2))
        flash_mask = np.clip(flash_band * flash * (0.45 + crack), 0.0, 0.75)
        out = out * (1.0 - flash_mask[..., None]) + white * flash_mask[..., None]

    return Image.fromarray(np.clip(out, 0, 255).astype(np.uint8), "RGB")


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
    background_stone_color: Color = (7, 9, 11),
    background_moss_color: Color = (18, 54, 34),
    background_sky_reflection_color: Color = (128, 188, 210),
    moss_intensity: float = 0.0,
    stone_texture_intensity: float = 0.0,
    sky_reflection_intensity: float = 0.0,
    japanese_garden_bg_blend: float = 0.0,
) -> Image.Image:
    butterfly_luminance = _average_butterfly_luminance(frame)
    bg = _soft_blue_background(
        frame.size,
        background,
        butterfly_luminance,
        max_background_brightness_ratio,
        max(background_noise_strength, background_water_ambience),
        t,
        stone_color=background_stone_color,
        moss_color=background_moss_color,
        sky_reflection_color=background_sky_reflection_color,
        moss_intensity=moss_intensity,
        stone_texture_intensity=stone_texture_intensity,
        sky_reflection_intensity=sky_reflection_intensity,
        japanese_garden_bg_blend=japanese_garden_bg_blend,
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
    background_stone_color: Color = (7, 9, 11),
    background_moss_color: Color = (18, 54, 34),
    background_sky_reflection_color: Color = (128, 188, 210),
    moss_intensity: float = 0.0,
    stone_texture_intensity: float = 0.0,
    sky_reflection_intensity: float = 0.0,
    japanese_garden_bg_blend: float = 0.0,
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
    enable_mercury_phase: bool = False,
    mercury_visibility: float = 0.0,
    mercury_to_marble: float = 0.0,
    marble_to_mercury: float = 0.0,
    mercury_base_color: Color = (122, 132, 138),
    mercury_highlight_color: Color = (238, 244, 246),
    mercury_shadow_color: Color = (14, 17, 20),
    mercury_reflection_color: Color = (126, 170, 190),
    mercury_intensity: float = 0.82,
    mercury_alpha: float = 0.58,
    mercury_smoothness: float = 0.78,
    mercury_flow_speed: float = 0.13,
    mercury_distortion_strength: float = 1.15,
    mercury_specular_strength: float = 0.72,
    mercury_to_marble_blend: float = 0.74,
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
    enable_fracture_layer: bool = False,
    fracture_visibility: float = 0.0,
    fracture_emergence: float = 0.0,
    fracture_dissolution: float = 0.0,
    fracture_intensity: float = 0.72,
    fracture_alpha: float = 0.42,
    fracture_line_thickness: float = 1.45,
    fracture_scale: float = 0.082,
    fracture_color_palette: tuple[Color, ...] = (
        (78, 245, 255),
        (34, 118, 255),
        (126, 92, 255),
        (226, 70, 216),
        (232, 238, 244),
    ),
    fracture_emergence_boost: float = 0.92,
    fracture_dissolution_boost: float = 0.86,
    fracture_visible_decay: float = 0.16,
    fracture_attraction_to_butterfly: float = 0.82,
    fracture_animation_speed: float = 0.22,
    fracture_blend_mode: str = "screen",
    fracture_edge_bias: float = 0.66,
    enable_chromatic_code_layer: bool = False,
    chromatic_mercury_to_marble: float = 0.0,
    chromatic_marble_birth: float = 0.0,
    chromatic_emergence: float = 0.0,
    chromatic_visible: float = 0.0,
    chromatic_dissolution: float = 0.0,
    chromatic_attraction: float = 0.0,
    chromatic_code_intensity: float = 0.58,
    chromatic_code_alpha: float = 0.34,
    chromatic_code_scale: float = 0.045,
    chromatic_code_cell_scale: float = 0.095,
    chromatic_code_drift_speed: float = 0.11,
    chromatic_code_warp_strength: float = 1.25,
    chromatic_code_color_palette: tuple[Color, ...] = (
        (44, 235, 255),
        (22, 104, 255),
        (118, 80, 255),
        (224, 232, 240),
        (208, 64, 216),
    ),
    chromatic_code_warm_accent_blend: float = 0.18,
    chromatic_code_edge_blend: float = 0.32,
    chromatic_code_attraction_to_butterfly: float = 0.72,
    chromatic_code_in_mercury_to_marble: float = 0.54,
    chromatic_code_in_marble_birth: float = 0.58,
    chromatic_code_in_emergence: float = 0.70,
    chromatic_code_in_visible: float = 0.08,
    chromatic_code_in_dissolution: float = 0.68,
    enable_warm_accents: bool = False,
    warm_accent_palette: tuple[Color, ...] = (),
    warm_accent_intensity: float = 0.52,
    warm_accent_alpha: float = 0.34,
    fracture_warm_blend: float = 0.30,
    marble_warm_blend: float = 0.075,
    wing_warm_highlight_blend: float = 0.035,
    warm_accent_in_emergence: float = 1.0,
    warm_accent_in_visible: float = 0.10,
    warm_accent_in_dissolution: float = 0.92,
    enable_magenta_accent: bool = False,
    magenta_accent_color: Color = (255, 24, 235),
    magenta_accent_boost: float = 1.0,
    fracture_magenta_blend: float = 0.34,
    chromatic_code_magenta_blend: float = 0.44,
    magenta_accent_in_visible: float = 0.06,
    magenta_accent_in_transition: float = 1.0,
    enable_prism_flash: bool = False,
    prism_flash: float = 0.0,
    prism_flash_intensity: float = 0.72,
    prism_flash_alpha: float = 0.36,
    prism_flash_color: Color = (246, 252, 255),
    prism_flash_width: float = 0.18,
    prism_flash_refraction_boost: float = 1.15,
    prism_flash_fade_speed: float = 0.86,
    prism_layer_frontmost: bool = False,
    enable_shatter_transition: bool = False,
    shatter_hit: float = 0.0,
    shatter_amount: float = 0.0,
    shatter_decay: float = 0.0,
    shatter_offset_pixels: float = 5.0,
    shatter_gap_width: float = 1.6,
    shatter_edge_glow: float = 0.78,
    shatter_prism_color_blend: float = 0.84,
    shatter_hit_flash: float = 0.92,
    shatter_jitter_pixels: float = 1.0,
    shatter_darken: float = 0.22,
    shatter_leak_alpha: float = 0.42,
    shatter_leak_intensity: float = 0.76,
    shatter_leak_spread: float = 5.5,
    shatter_crack_erosion: float = 0.68,
    shatter_crack_spread_pixels: float = 4.5,
    shatter_asymmetry: float = 0.82,
    shatter_branch_split: float = 0.62,
    shatter_uneven_offset: float = 0.70,
    shatter_radial_burst: float = 0.88,
    shatter_glass_hardness: float = 0.86,
    shatter_impact_ring: float = 0.72,
    shatter_bevel_shadow: float = 0.64,
    shatter_spiderweb_intensity: float = 0.74,
    shatter_web_ring_spacing: float = 10.5,
    shatter_web_irregularity: float = 0.68,
    shatter_web_lopsidedness: float = 0.82,
    shatter_web_missing_arcs: float = 0.72,
    shatter_frame_exit_drift: float = 2.35,
    shatter_fragment_tumble: float = 1.25,
    shatter_outer_crack_thickness: float = 1.25,
    shatter_center_micro_cracks: float = 0.78,
    shatter_crack_residue_after_exit: float = 0.12,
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
    warm_transition_phase = np.clip(
        fracture_emergence * warm_accent_in_emergence
        + fracture_dissolution * warm_accent_in_dissolution
        + max(0.0, 1.0 - max(fracture_emergence, fracture_dissolution)) * fracture_visibility * warm_accent_in_visible,
        0.0,
        1.0,
    )
    src = apply_warm_wing_accent(
        src,
        t=t,
        enabled=enable_warm_accents,
        warm_phase=warm_transition_phase,
        warm_palette=warm_accent_palette,
        warm_intensity=warm_accent_intensity,
        warm_alpha=warm_accent_alpha,
        wing_warm_highlight_blend=wing_warm_highlight_blend,
    )
    butterfly_alpha = src.getchannel("A")

    frame = alpha_composite_on_background(
        src,
        background=background,
        max_background_brightness_ratio=max_background_brightness_ratio,
        background_noise_strength=background_noise_strength,
        background_water_ambience=background_water_ambience,
        t=t,
        background_stone_color=background_stone_color,
        background_moss_color=background_moss_color,
        background_sky_reflection_color=background_sky_reflection_color,
        moss_intensity=moss_intensity,
        stone_texture_intensity=stone_texture_intensity,
        sky_reflection_intensity=sky_reflection_intensity,
        japanese_garden_bg_blend=japanese_garden_bg_blend,
    )
    frame = apply_mercury_mirror_overlay(
        frame,
        t=t,
        enabled=enable_mercury_phase,
        mercury_visibility=mercury_visibility,
        mercury_to_marble=mercury_to_marble,
        marble_to_mercury=marble_to_mercury,
        base_color=mercury_base_color,
        highlight_color=mercury_highlight_color,
        shadow_color=mercury_shadow_color,
        reflection_color=mercury_reflection_color,
        intensity=mercury_intensity,
        alpha=mercury_alpha,
        smoothness=mercury_smoothness,
        flow_speed=mercury_flow_speed,
        distortion_strength=mercury_distortion_strength,
        specular_strength=mercury_specular_strength,
        mercury_to_marble_blend=mercury_to_marble_blend,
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
        enable_warm_accents=enable_warm_accents,
        warm_palette=warm_accent_palette,
        warm_phase=warm_transition_phase,
        warm_intensity=warm_accent_intensity,
        warm_alpha=warm_accent_alpha,
        marble_warm_blend=marble_warm_blend,
    )
    chromatic_phase_strength = np.clip(
        chromatic_mercury_to_marble * chromatic_code_in_mercury_to_marble
        + chromatic_marble_birth * chromatic_code_in_marble_birth
        + chromatic_emergence * chromatic_code_in_emergence
        + chromatic_visible * chromatic_code_in_visible
        + chromatic_dissolution * chromatic_code_in_dissolution,
        0.0,
        1.0,
    )
    chromatic_magenta_phase = np.clip(
        (
            chromatic_mercury_to_marble
            + chromatic_marble_birth
            + chromatic_emergence
            + chromatic_dissolution
        ) * magenta_accent_in_transition
        + chromatic_visible * magenta_accent_in_visible,
        0.0,
        1.0,
    )
    active_prism_flash = np.clip(prism_flash if enable_prism_flash else 0.0, 0.0, 1.0)
    flash_refraction = prism_flash_refraction_boost if enable_prism_flash else 0.0

    def apply_prism_stack(base_frame: Image.Image) -> Image.Image:
        out = apply_chromatic_code_marble_overlay(
            base_frame,
            butterfly_alpha=butterfly_alpha,
            t=t,
            enabled=enable_chromatic_code_layer,
            phase_strength=chromatic_phase_strength,
            attraction=chromatic_attraction,
            intensity=chromatic_code_intensity,
            alpha=chromatic_code_alpha,
            scale=chromatic_code_scale,
            cell_scale=chromatic_code_cell_scale,
            drift_speed=chromatic_code_drift_speed,
            warp_strength=chromatic_code_warp_strength,
            color_palette=chromatic_code_color_palette,
            warm_palette=warm_accent_palette,
            warm_accent_blend=chromatic_code_warm_accent_blend,
            edge_blend=chromatic_code_edge_blend,
            attraction_to_butterfly=chromatic_code_attraction_to_butterfly,
            enable_warm_accents=enable_warm_accents,
            enable_magenta_accent=enable_magenta_accent,
            magenta_color=magenta_accent_color,
            magenta_boost=magenta_accent_boost,
            magenta_blend=chromatic_code_magenta_blend,
            magenta_phase=chromatic_magenta_phase,
            prism_flash=active_prism_flash,
            prism_refraction_boost=flash_refraction,
        )
        out = apply_prism_fracture_overlay(
            out,
            butterfly_alpha=butterfly_alpha,
            t=t,
            enabled=enable_fracture_layer,
            fracture_visibility=fracture_visibility,
            fracture_emergence=fracture_emergence,
            fracture_dissolution=fracture_dissolution,
            intensity=fracture_intensity,
            alpha=fracture_alpha,
            line_thickness=fracture_line_thickness,
            scale=fracture_scale,
            color_palette=fracture_color_palette,
            emergence_boost=fracture_emergence_boost,
            dissolution_boost=fracture_dissolution_boost,
            visible_decay=fracture_visible_decay,
            attraction_to_butterfly=fracture_attraction_to_butterfly,
            animation_speed=fracture_animation_speed,
            blend_mode=fracture_blend_mode,
            edge_bias=fracture_edge_bias,
            enable_warm_accents=enable_warm_accents,
            warm_palette=warm_accent_palette,
            warm_intensity=warm_accent_intensity,
            warm_alpha=warm_accent_alpha,
            fracture_warm_blend=fracture_warm_blend,
            warm_in_emergence=warm_accent_in_emergence,
            warm_in_visible=warm_accent_in_visible,
            warm_in_dissolution=warm_accent_in_dissolution,
            enable_magenta_accent=enable_magenta_accent,
            magenta_color=magenta_accent_color,
            magenta_boost=magenta_accent_boost,
            fracture_magenta_blend=fracture_magenta_blend,
            magenta_in_visible=magenta_accent_in_visible,
            magenta_in_transition=magenta_accent_in_transition,
            prism_flash=active_prism_flash,
            prism_refraction_boost=flash_refraction,
        )
        return apply_prism_flash_overlay(
            out,
            butterfly_alpha=butterfly_alpha,
            t=t,
            enabled=enable_prism_flash,
            prism_flash=active_prism_flash,
            intensity=prism_flash_intensity,
            alpha=prism_flash_alpha,
            color=prism_flash_color,
            width=prism_flash_width,
            fade_speed=prism_flash_fade_speed,
        )

    if not prism_layer_frontmost:
        frame = apply_prism_stack(frame)

    frame = apply_front_water_ripple_overlay(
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
    if prism_layer_frontmost:
        frame = apply_prism_stack(frame)
    frame = apply_shatter_transition(
        frame,
        t=t,
        enabled=enable_shatter_transition,
        shatter_hit=shatter_hit,
        shatter_amount=shatter_amount,
        shatter_decay=shatter_decay,
        offset_pixels=shatter_offset_pixels,
        gap_width=shatter_gap_width,
        edge_glow=shatter_edge_glow,
        prism_color_blend=shatter_prism_color_blend,
        hit_flash=shatter_hit_flash,
        jitter_pixels=shatter_jitter_pixels,
        darken=shatter_darken,
        leak_alpha=shatter_leak_alpha,
        leak_intensity=shatter_leak_intensity,
        leak_spread=shatter_leak_spread,
        crack_erosion=shatter_crack_erosion,
        crack_spread_pixels=shatter_crack_spread_pixels,
        asymmetry=shatter_asymmetry,
        branch_split=shatter_branch_split,
        uneven_offset=shatter_uneven_offset,
        radial_burst=shatter_radial_burst,
        glass_hardness=shatter_glass_hardness,
        impact_ring=shatter_impact_ring,
        bevel_shadow=shatter_bevel_shadow,
        spiderweb_intensity=shatter_spiderweb_intensity,
        web_ring_spacing=shatter_web_ring_spacing,
        web_irregularity=shatter_web_irregularity,
        web_lopsidedness=shatter_web_lopsidedness,
        web_missing_arcs=shatter_web_missing_arcs,
        frame_exit_drift=shatter_frame_exit_drift,
        fragment_tumble=shatter_fragment_tumble,
        outer_crack_thickness=shatter_outer_crack_thickness,
        center_micro_cracks=shatter_center_micro_cracks,
        crack_residue_after_exit=shatter_crack_residue_after_exit,
    )
    return frame
