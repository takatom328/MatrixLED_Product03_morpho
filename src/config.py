from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class Config:
    project_root: Path = Path(__file__).resolve().parents[1]
    frame_dir: Path = project_root / "assets" / "morpho" / "frames"
    docs_dir: Path = project_root / "docs"
    width: int = 128
    height: int = 128
    scale: int = 4
    fps: int = 12
    background: tuple[int, int, int] = (0, 0, 0)
    background_max_brightness_ratio: float = 0.15
    use_shader: bool = True
    wing_color_mode: str = "recolor"  # "source" keeps PNG colors; "recolor" applies the palette below.
    recolor_strength: float = 0.92
    wing_gradient_dark: tuple[int, int, int] = (4, 18, 74)
    wing_gradient_mid: tuple[int, int, int] = (0, 92, 190)
    wing_gradient_light: tuple[int, int, int] = (42, 230, 255)
    structural_shimmer_strength: float = 0.38
    structural_shimmer_color: tuple[int, int, int] = (90, 245, 255)
    pose_width_ratios: tuple[float, ...] = (
        1.00,  # open
        0.88,  # half_down
        0.70,  # closed
        0.93,  # half_up
    )
    pose_color_profiles: tuple[dict[str, float], ...] = (
        {"brightness": 1.16, "cyan_shift": 0.22, "purple_shift": 0.00, "shimmer": 1.10},  # open
        {"brightness": 0.86, "cyan_shift": 0.04, "purple_shift": 0.04, "shimmer": 0.75},  # half_down
        {"brightness": 0.62, "cyan_shift": 0.00, "purple_shift": 0.34, "shimmer": 0.35},  # closed
        {"brightness": 1.20, "cyan_shift": 0.24, "purple_shift": 0.00, "shimmer": 2.10},  # half_up
    )
    frame_names: tuple[str, ...] = (
        "morpho_000_open.png",
        "morpho_001_half_down.png",
        "morpho_002_closed.png",
        "morpho_003_half_up.png",
    )


CONFIG = Config()
