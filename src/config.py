from dataclasses import dataclass
from pathlib import Path


WATER_RIPPLE_PRESETS = {
    "subtle": {
        "intensity": 0.22,
        "alpha": 0.12,
        "line_thickness": 0.085,
        "wing_reflection_blend": 0.18,
        "background_water_ambience": 0.014,
    },
    "ethereal": {
        "intensity": 0.34,
        "alpha": 0.18,
        "line_thickness": 0.105,
        "wing_reflection_blend": 0.26,
        "background_water_ambience": 0.024,
    },
    "silver_caustics": {
        "intensity": 0.46,
        "alpha": 0.24,
        "line_thickness": 0.075,
        "wing_reflection_blend": 0.34,
        "background_water_ambience": 0.028,
    },
    "visibility_check": {
        "intensity": 0.50,
        "alpha": 0.38,
        "line_thickness": 2.2,
        "wing_reflection_blend": 0.45,
        "background_water_ambience": 0.10,
    },
}


@dataclass(frozen=True)
class Config:
    project_root: Path = Path(__file__).resolve().parents[1]
    frame_dir: Path = project_root / "assets" / "morpho" / "frames"
    docs_dir: Path = project_root / "docs"
    width: int = 128
    height: int = 128
    scale: int = 4
    fps: int = 60
    gif_fps: int = 24
    background: tuple[int, int, int] = (0, 0, 0)
    background_max_brightness_ratio: float = 0.15
    background_noise_strength: float = 0.018
    BACKGROUND_STONE_COLOR: tuple[int, int, int] = (7, 9, 11)
    BACKGROUND_MOSS_COLOR: tuple[int, int, int] = (18, 54, 34)
    BACKGROUND_SKY_REFLECTION_COLOR: tuple[int, int, int] = (128, 188, 210)
    MOSS_INTENSITY: float = 0.16
    STONE_TEXTURE_INTENSITY: float = 0.28
    SKY_REFLECTION_INTENSITY: float = 0.10
    JAPANESE_GARDEN_BG_BLEND: float = 0.82
    ENABLE_WATER_RIPPLE_OVERLAY: bool = True
    WATER_RIPPLE_PRESET: str = "visibility_check"
    WATER_RIPPLE_SPEED: float = 0.16
    WATER_RIPPLE_SCALE: float = 0.04
    WATER_RIPPLE_INTENSITY: float = 0.50
    WATER_RIPPLE_ALPHA: float = 0.38
    WATER_RIPPLE_LINE_THICKNESS: float = 2.2
    WATER_RIPPLE_COLOR: tuple[int, int, int] = (210, 220, 230)
    WATER_RIPPLE_SECONDARY_SPEED: float = 0.07
    WATER_RIPPLE_SECONDARY_SCALE: float = 0.075
    WATER_RIPPLE_SECONDARY_INTENSITY: float = 0.25
    WATER_SURFACE_DISTORTION_STRENGTH: float = 1.5
    WING_REFLECTION_BLEND: float = 0.45
    BACKGROUND_WATER_AMBIENCE: float = 0.10
    LIGHT_DIRECTION_MODE: str = "front"
    ENABLE_FLAP_DRIVEN_WATER: bool = True
    FLAP_TO_RIPPLE_INTENSITY: float = 0.35
    FLAP_TO_RIPPLE_ALPHA: float = 0.20
    FLAP_TO_DISTORTION: float = 0.30
    FLAP_TO_FLOW_SHIFT: float = 1.5
    FLAP_RESPONSE_SMOOTHING: float = 0.12
    FLAP_RESPONSE_DECAY: float = 0.90
    FLAP_RESPONSE_DELAY_SEC: float = 0.15
    LOOP_TOTAL_DURATION_SEC: float = 10.0
    PHASE_WATER_ONLY_RATIO: float = 0.12
    PHASE_MERCURY_RATIO: float = 0.12
    PHASE_MERCURY_TO_MARBLE_RATIO: float = 0.10
    PHASE_MARBLE_BIRTH_RATIO: float = 0.11
    PHASE_MARBLE_TO_BUTTERFLY_RATIO: float = 0.20
    PHASE_VISIBLE_RATIO: float = 0.22
    PHASE_BUTTERFLY_TO_MARBLE_RATIO: float = 0.13
    PHASE_MARBLE_FADE_RATIO: float = 0.10
    PHASE_EMERGENCE_RATIO: float = 0.22  # Legacy alias kept for older scripts.
    PHASE_DISSOLUTION_RATIO: float = 0.20  # Legacy alias kept for older scripts.
    PHASE_BACK_TO_WATER_RATIO: float = 0.08  # Legacy alias kept for older scripts.
    ENABLE_BUTTERFLY_EMERGENCE: bool = True
    EMERGENCE_NOISE_SCALE: float = 0.075
    EMERGENCE_THRESHOLD_SOFTNESS: float = 0.22
    EMERGENCE_EDGE_FIRST: float = 0.32
    COLOR_REVEAL_DELAY: float = 0.24
    DISSOLUTION_WATER_BLEND: float = 0.70
    WATER_ONLY_RIPPLE_INTENSITY: float = 0.62
    VISIBLE_BUTTERFLY_RIPPLE_INTENSITY: float = 0.44
    ENABLE_MERCURY_PHASE: bool = True
    MERCURY_BASE_COLOR: tuple[int, int, int] = (122, 132, 138)
    MERCURY_HIGHLIGHT_COLOR: tuple[int, int, int] = (238, 244, 246)
    MERCURY_SHADOW_COLOR: tuple[int, int, int] = (14, 17, 20)
    MERCURY_REFLECTION_COLOR: tuple[int, int, int] = (126, 170, 190)
    MERCURY_INTENSITY: float = 0.82
    MERCURY_ALPHA: float = 0.58
    MERCURY_SMOOTHNESS: float = 0.78
    MERCURY_FLOW_SPEED: float = 0.13
    MERCURY_DISTORTION_STRENGTH: float = 1.15
    MERCURY_SPECULAR_STRENGTH: float = 0.72
    MERCURY_TO_MARBLE_BLEND: float = 0.74
    ENABLE_MARBLE_TRANSITION: bool = True
    MARBLE_SCALE: float = 0.055
    MARBLE_SPEED: float = 0.18
    MARBLE_WARP_STRENGTH: float = 1.8
    MARBLE_INTENSITY: float = 0.72
    MARBLE_ALPHA: float = 0.52
    MARBLE_COLOR: tuple[int, int, int] = (214, 220, 224)
    MARBLE_SECONDARY_SCALE: float = 0.095
    MARBLE_SECONDARY_SPEED: float = 0.09
    MARBLE_TO_BUTTERFLY_ATTRACTION: float = 0.88
    MARBLE_EDGE_REVEAL: float = 0.42
    MARBLE_COLOR_REVEAL_DELAY: float = 0.34
    BUTTERFLY_TO_MARBLE_DISSOLVE: float = 0.78
    MARBLE_FADE_OUT: float = 0.92
    ENABLE_FRACTURE_LAYER: bool = True
    FRACTURE_INTENSITY: float = 0.72
    FRACTURE_ALPHA: float = 0.42
    FRACTURE_LINE_THICKNESS: float = 1.45
    FRACTURE_SCALE: float = 0.082
    FRACTURE_COLOR_PALETTE: tuple[tuple[int, int, int], ...] = (
        (78, 245, 255),   # cyan
        (34, 118, 255),   # electric blue
        (126, 92, 255),   # violet
        (226, 70, 216),   # magenta, used sparingly
        (232, 238, 244),  # silver white
    )
    FRACTURE_EMERGENCE_BOOST: float = 0.92
    FRACTURE_DISSOLUTION_BOOST: float = 0.86
    FRACTURE_VISIBLE_DECAY: float = 0.16
    FRACTURE_ATTRACTION_TO_BUTTERFLY: float = 0.82
    FRACTURE_ANIMATION_SPEED: float = 0.22
    FRACTURE_BLEND_MODE: str = "screen"  # "screen", "add", or "lighten".
    FRACTURE_EDGE_BIAS: float = 0.66
    ENABLE_CHROMATIC_CODE_LAYER: bool = True
    CHROMATIC_CODE_INTENSITY: float = 0.58
    CHROMATIC_CODE_ALPHA: float = 0.34
    CHROMATIC_CODE_SCALE: float = 0.045
    CHROMATIC_CODE_CELL_SCALE: float = 0.095
    CHROMATIC_CODE_DRIFT_SPEED: float = 0.11
    CHROMATIC_CODE_WARP_STRENGTH: float = 1.25
    CHROMATIC_CODE_COLOR_PALETTE: tuple[tuple[int, int, int], ...] = (
        (44, 235, 255),   # cyan
        (22, 104, 255),   # electric blue
        (118, 80, 255),   # violet
        (224, 232, 240),  # silver white
        (208, 64, 216),   # magenta accent
    )
    CHROMATIC_CODE_WARM_ACCENT_BLEND: float = 0.18
    CHROMATIC_CODE_EDGE_BLEND: float = 0.32
    CHROMATIC_CODE_ATTRACTION_TO_BUTTERFLY: float = 0.72
    CHROMATIC_CODE_IN_MERCURY_TO_MARBLE: float = 0.54
    CHROMATIC_CODE_IN_MARBLE_BIRTH: float = 0.58
    CHROMATIC_CODE_IN_EMERGENCE: float = 0.70
    CHROMATIC_CODE_IN_VISIBLE: float = 0.08
    CHROMATIC_CODE_IN_DISSOLUTION: float = 0.68
    ENABLE_WARM_ACCENTS: bool = True
    WARM_ACCENT_PALETTE: tuple[tuple[int, int, int], ...] = (
        (255, 178, 64),   # amber
        (255, 216, 96),   # gold
        (255, 126, 58),   # orange
        (255, 92, 112),   # coral
    )
    WARM_ACCENT_INTENSITY: float = 0.52
    WARM_ACCENT_ALPHA: float = 0.34
    FRACTURE_WARM_BLEND: float = 0.30
    MARBLE_WARM_BLEND: float = 0.075
    WING_WARM_HIGHLIGHT_BLEND: float = 0.035
    WARM_ACCENT_IN_EMERGENCE: float = 1.00
    WARM_ACCENT_IN_VISIBLE: float = 0.10
    WARM_ACCENT_IN_DISSOLUTION: float = 0.92
    ENABLE_MAGENTA_ACCENT: bool = True
    MAGENTA_ACCENT_COLOR: tuple[int, int, int] = (255, 24, 235)
    MAGENTA_ACCENT_BOOST: float = 1.35
    FRACTURE_MAGENTA_BLEND: float = 0.34
    CHROMATIC_CODE_MAGENTA_BLEND: float = 0.44
    MAGENTA_ACCENT_IN_VISIBLE: float = 0.06
    MAGENTA_ACCENT_IN_TRANSITION: float = 1.00
    ENABLE_PRISM_FLASH: bool = True
    PRISM_FLASH_INTENSITY: float = 0.72
    PRISM_FLASH_ALPHA: float = 0.36
    PRISM_FLASH_COLOR: tuple[int, int, int] = (246, 252, 255)
    PRISM_FLASH_WIDTH: float = 0.18
    PRISM_FLASH_REFRACTION_BOOST: float = 1.15
    PRISM_FLASH_FADE_SPEED: float = 0.86
    PRISM_LAYER_FRONTMOST: bool = True
    ENABLE_SHATTER_TRANSITION: bool = True
    SHATTER_OFFSET_PIXELS: float = 7.0
    SHATTER_GAP_WIDTH: float = 2.1
    SHATTER_EDGE_GLOW: float = 0.38
    SHATTER_PRISM_COLOR_BLEND: float = 0.84
    SHATTER_HIT_FLASH: float = 0.92
    SHATTER_JITTER_PIXELS: float = 1.0
    SHATTER_DARKEN: float = 0.34
    SHATTER_LEAK_ALPHA: float = 0.46
    SHATTER_LEAK_INTENSITY: float = 0.82
    SHATTER_LEAK_SPREAD: float = 6.8
    SHATTER_CRACK_EROSION: float = 0.68
    SHATTER_CRACK_SPREAD_PIXELS: float = 6.0
    SHATTER_ASYMMETRY: float = 0.82
    SHATTER_BRANCH_SPLIT: float = 0.62
    SHATTER_UNEVEN_OFFSET: float = 0.70
    SHATTER_RADIAL_BURST: float = 0.88
    SHATTER_GLASS_HARDNESS: float = 0.86
    SHATTER_IMPACT_RING: float = 0.72
    SHATTER_BEVEL_SHADOW: float = 0.82
    SHATTER_SPIDERWEB_INTENSITY: float = 0.92
    SHATTER_WEB_RING_SPACING: float = 10.5
    SHATTER_WEB_IRREGULARITY: float = 0.68
    SHATTER_WEB_LOPSIDEDNESS: float = 0.82
    SHATTER_WEB_MISSING_ARCS: float = 0.72
    SHATTER_FRAME_EXIT_DRIFT: float = 2.35
    SHATTER_FRAGMENT_TUMBLE: float = 1.25
    SHATTER_OUTER_CRACK_THICKNESS: float = 1.25
    SHATTER_CENTER_MICRO_CRACKS: float = 1.00
    SHATTER_CRACK_RESIDUE_AFTER_EXIT: float = 0.04
    use_shader: bool = True
    wing_color_mode: str = "recolor"  # "source" keeps PNG colors; "recolor" applies the palette below.
    recolor_strength: float = 0.92
    wing_gradient_dark: tuple[int, int, int] = (4, 18, 74)
    wing_gradient_mid: tuple[int, int, int] = (0, 92, 190)
    wing_gradient_light: tuple[int, int, int] = (42, 230, 255)
    structural_shimmer_strength: float = 0.38
    structural_shimmer_color: tuple[int, int, int] = (90, 245, 255)
    cyan_highlight_band_strength: float = 0.08
    frame_hold_seconds: tuple[float, ...] = (
        0.120,  # open
        0.070,  # half_down
        0.050,  # closed
        0.090,  # half_up
    )
    pose_width_ratios: tuple[float, ...] = (
        1.00,  # open
        0.88,  # half_down
        0.70,  # closed
        0.93,  # half_up
    )
    pose_color_profiles: tuple[dict[str, float], ...] = (
        {"brightness": 1.14, "cyan_shift": 0.18, "purple_shift": 0.00, "shimmer": 1.05},  # open
        {"brightness": 0.98, "cyan_shift": 0.06, "purple_shift": 0.02, "shimmer": 0.90},  # half_down
        {"brightness": 0.89, "cyan_shift": 0.00, "purple_shift": 0.14, "shimmer": 0.65},  # closed
        {"brightness": 1.05, "cyan_shift": 0.12, "purple_shift": 0.00, "shimmer": 1.18},  # half_up
    )
    drift_x_amplitude: float = 1.0
    drift_y_amplitude: float = 3.0
    drift_x_period_seconds: float = 3.1
    drift_y_period_seconds: float = 2.2
    flap_bob_amplitude: float = 0.25
    rotation_amplitude_degrees: float = 2.0
    rotation_period_seconds: float = 2.6
    flap_brightness_strength: float = 0.0
    asymmetry_strength: float = 0.05
    highlight_drift_strength: float = 0.03
    frame_names: tuple[str, ...] = (
        "morpho_000_open.png",
        "morpho_001_half_down.png",
        "morpho_002_closed.png",
        "morpho_003_half_up.png",
    )


CONFIG = Config()
