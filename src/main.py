import time
from config import CONFIG
from asset_loader import load_animation_frames
from renderer import render_frame
from preview_output import PreviewOutput


def main() -> None:
    frames = load_animation_frames(
        CONFIG.frame_dir,
        (CONFIG.width, CONFIG.height),
        CONFIG.frame_names,
    )
    output = PreviewOutput(CONFIG.width, CONFIG.height, CONFIG.scale)

    start = time.monotonic()
    frame_index = 0
    try:
        while True:
            frame = render_frame(
                frames,
                frame_index,
                start,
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
            )
            if not output.show(frame, fps=CONFIG.fps):
                break
            frame_index += 1
    finally:
        output.close()


if __name__ == "__main__":
    main()
