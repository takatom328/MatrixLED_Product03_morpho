"""Export the current PC-preview animation as a 128x128 GIF.

Usage:
    python tools/export_preview_gif.py
"""

import sys

from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[1]
SRC_DIR = PROJECT_ROOT / "src"
sys.path.insert(0, str(SRC_DIR))

from asset_loader import load_animation_frames  # noqa: E402
from config import CONFIG  # noqa: E402
from renderer import render_frame  # noqa: E402


def main() -> None:
    frames = load_animation_frames(
        CONFIG.frame_dir,
        (CONFIG.width, CONFIG.height),
        CONFIG.frame_names,
    )

    rendered = [
        render_frame(
            frames,
            frame_index,
            start_time=0.0,
            use_shader=CONFIG.use_shader,
            background=CONFIG.background,
            max_background_brightness_ratio=CONFIG.background_max_brightness_ratio,
            wing_color_mode=CONFIG.wing_color_mode,
            wing_palette=(
                CONFIG.wing_gradient_dark,
                CONFIG.wing_gradient_mid,
                CONFIG.wing_gradient_light,
            ),
            recolor_strength=CONFIG.recolor_strength,
            structural_shimmer_strength=CONFIG.structural_shimmer_strength,
            structural_shimmer_color=CONFIG.structural_shimmer_color,
            pose_width_ratios=CONFIG.pose_width_ratios,
            pose_color_profiles=CONFIG.pose_color_profiles,
            now=frame_index / CONFIG.fps,
        )
        for frame_index in range(len(frames))
    ]

    CONFIG.docs_dir.mkdir(parents=True, exist_ok=True)
    output_path = CONFIG.docs_dir / "morpho_preview_128.gif"
    rendered[0].save(
        output_path,
        save_all=True,
        append_images=rendered[1:],
        duration=round(1000 / CONFIG.fps),
        loop=0,
    )
    print(f"wrote {output_path}")


if __name__ == "__main__":
    main()
