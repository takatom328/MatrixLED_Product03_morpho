from dataclasses import replace
from config import Config

LED_CONFIG = replace(
    Config(),
    # --- 全体の彩度・明るさ ---
    background_max_brightness_ratio=0.22,
    structural_shimmer_strength=0.52,
    pose_color_profiles=(
        {"brightness": 1.28, "cyan_shift": 0.22, "purple_shift": 0.00, "shimmer": 1.15},  # open
        {"brightness": 1.10, "cyan_shift": 0.10, "purple_shift": 0.02, "shimmer": 1.00},  # half_down
        {"brightness": 0.98, "cyan_shift": 0.04, "purple_shift": 0.16, "shimmer": 0.75},  # closed
        {"brightness": 1.18, "cyan_shift": 0.16, "purple_shift": 0.00, "shimmer": 1.28},  # half_up
    ),
    # --- マーキュリーフェーズ ---
    MERCURY_INTENSITY=0.95,
    MERCURY_ALPHA=0.78,
    MERCURY_SPECULAR_STRENGTH=0.88,
    # --- マーブルフェーズ ---
    MARBLE_INTENSITY=0.90,
    MARBLE_ALPHA=0.72,
)

CACHE_FPS = 30
