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
    LOOP_TOTAL_DURATION_SEC: float = 8.0
    PHASE_WATER_ONLY_RATIO: float = 0.16
    PHASE_MARBLE_BIRTH_RATIO: float = 0.14
    PHASE_MARBLE_TO_BUTTERFLY_RATIO: float = 0.22
    PHASE_VISIBLE_RATIO: float = 0.28
    PHASE_BUTTERFLY_TO_MARBLE_RATIO: float = 0.14
    PHASE_MARBLE_FADE_RATIO: float = 0.06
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
