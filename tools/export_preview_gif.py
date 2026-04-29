"""Export the current PC-preview animation as a 128x128 GIF.

Usage:
    python tools/export_preview_gif.py
"""

import sys

from math import ceil
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[1]
SRC_DIR = PROJECT_ROOT / "src"
sys.path.insert(0, str(SRC_DIR))

from animation_timing import sample_loop_state, sample_pose  # noqa: E402
from asset_loader import load_animation_frames  # noqa: E402
from config import CONFIG  # noqa: E402
from renderer import render_frame  # noqa: E402


def main() -> None:
    frames = load_animation_frames(
        CONFIG.frame_dir,
        (CONFIG.width, CONFIG.height),
        CONFIG.frame_names,
    )

    total_duration = CONFIG.LOOP_TOTAL_DURATION_SEC
    export_fps = getattr(CONFIG, "gif_fps", CONFIG.fps)
    frame_count = max(1, ceil(total_duration * export_fps))
    rendered = []
    for output_index in range(frame_count):
        t = output_index / export_fps
        pose = sample_pose(
            t,
            CONFIG.frame_hold_seconds,
            response_delay_sec=CONFIG.FLAP_RESPONSE_DELAY_SEC,
            response_smoothing=CONFIG.FLAP_RESPONSE_SMOOTHING,
            response_decay=CONFIG.FLAP_RESPONSE_DECAY,
        )
        loop_state = sample_loop_state(
            t,
            CONFIG.LOOP_TOTAL_DURATION_SEC,
            (
                CONFIG.PHASE_WATER_ONLY_RATIO,
                CONFIG.PHASE_MERCURY_RATIO,
                CONFIG.PHASE_MERCURY_TO_MARBLE_RATIO,
                CONFIG.PHASE_MARBLE_BIRTH_RATIO,
                CONFIG.PHASE_MARBLE_TO_BUTTERFLY_RATIO,
                CONFIG.PHASE_VISIBLE_RATIO,
                CONFIG.PHASE_BUTTERFLY_TO_MARBLE_RATIO,
                CONFIG.PHASE_MARBLE_FADE_RATIO,
            ),
            color_reveal_delay=CONFIG.MARBLE_COLOR_REVEAL_DELAY,
            water_only_ripple_intensity=CONFIG.WATER_ONLY_RIPPLE_INTENSITY,
            visible_butterfly_ripple_intensity=CONFIG.VISIBLE_BUTTERFLY_RIPPLE_INTENSITY,
        )
        rendered.append(render_frame(
            frames,
            pose.pose_index,
            start_time=0.0,
            use_shader=CONFIG.use_shader,
            background=CONFIG.background,
            max_background_brightness_ratio=CONFIG.background_max_brightness_ratio,
            background_noise_strength=CONFIG.background_noise_strength,
            background_stone_color=CONFIG.BACKGROUND_STONE_COLOR,
            background_moss_color=CONFIG.BACKGROUND_MOSS_COLOR,
            background_sky_reflection_color=CONFIG.BACKGROUND_SKY_REFLECTION_COLOR,
            moss_intensity=CONFIG.MOSS_INTENSITY,
            stone_texture_intensity=CONFIG.STONE_TEXTURE_INTENSITY,
            sky_reflection_intensity=CONFIG.SKY_REFLECTION_INTENSITY,
            japanese_garden_bg_blend=CONFIG.JAPANESE_GARDEN_BG_BLEND,
            enable_water_ripple_overlay=CONFIG.ENABLE_WATER_RIPPLE_OVERLAY,
            water_ripple_speed=CONFIG.WATER_RIPPLE_SPEED,
            water_ripple_scale=CONFIG.WATER_RIPPLE_SCALE,
            water_ripple_intensity=CONFIG.WATER_RIPPLE_INTENSITY,
            water_ripple_alpha=CONFIG.WATER_RIPPLE_ALPHA,
            water_ripple_line_thickness=CONFIG.WATER_RIPPLE_LINE_THICKNESS,
            water_ripple_color=CONFIG.WATER_RIPPLE_COLOR,
            water_ripple_secondary_speed=CONFIG.WATER_RIPPLE_SECONDARY_SPEED,
            water_ripple_secondary_scale=CONFIG.WATER_RIPPLE_SECONDARY_SCALE,
            water_ripple_secondary_intensity=CONFIG.WATER_RIPPLE_SECONDARY_INTENSITY,
            water_surface_distortion_strength=CONFIG.WATER_SURFACE_DISTORTION_STRENGTH,
            wing_reflection_blend=CONFIG.WING_REFLECTION_BLEND,
            background_water_ambience=CONFIG.BACKGROUND_WATER_AMBIENCE,
            light_direction_mode=CONFIG.LIGHT_DIRECTION_MODE,
            enable_flap_driven_water=CONFIG.ENABLE_FLAP_DRIVEN_WATER,
            flap_response=pose.flap_response,
            flap_velocity=pose.flap_velocity,
            flap_to_ripple_intensity=CONFIG.FLAP_TO_RIPPLE_INTENSITY,
            flap_to_ripple_alpha=CONFIG.FLAP_TO_RIPPLE_ALPHA,
            flap_to_distortion=CONFIG.FLAP_TO_DISTORTION,
            flap_to_flow_shift=CONFIG.FLAP_TO_FLOW_SHIFT,
            enable_butterfly_emergence=CONFIG.ENABLE_BUTTERFLY_EMERGENCE,
            loop_phase=loop_state.loop_phase,
            butterfly_visibility=loop_state.butterfly_visibility,
            butterfly_color_strength=loop_state.butterfly_color_strength,
            butterfly_edge_strength=loop_state.butterfly_edge_strength,
            water_merge_strength=loop_state.water_merge_strength,
            ripple_intensity_scale=loop_state.ripple_intensity_scale,
            emergence_noise_scale=CONFIG.EMERGENCE_NOISE_SCALE,
            emergence_threshold_softness=CONFIG.EMERGENCE_THRESHOLD_SOFTNESS,
            emergence_edge_first=CONFIG.EMERGENCE_EDGE_FIRST,
            dissolution_water_blend=CONFIG.DISSOLUTION_WATER_BLEND,
            enable_mercury_phase=CONFIG.ENABLE_MERCURY_PHASE,
            mercury_visibility=loop_state.mercury_visibility,
            mercury_to_marble=loop_state.mercury_to_marble,
            marble_to_mercury=loop_state.marble_to_mercury,
            mercury_base_color=CONFIG.MERCURY_BASE_COLOR,
            mercury_highlight_color=CONFIG.MERCURY_HIGHLIGHT_COLOR,
            mercury_shadow_color=CONFIG.MERCURY_SHADOW_COLOR,
            mercury_reflection_color=CONFIG.MERCURY_REFLECTION_COLOR,
            mercury_intensity=CONFIG.MERCURY_INTENSITY,
            mercury_alpha=CONFIG.MERCURY_ALPHA,
            mercury_smoothness=CONFIG.MERCURY_SMOOTHNESS,
            mercury_flow_speed=CONFIG.MERCURY_FLOW_SPEED,
            mercury_distortion_strength=CONFIG.MERCURY_DISTORTION_STRENGTH,
            mercury_specular_strength=CONFIG.MERCURY_SPECULAR_STRENGTH,
            mercury_to_marble_blend=CONFIG.MERCURY_TO_MARBLE_BLEND,
            enable_marble_transition=CONFIG.ENABLE_MARBLE_TRANSITION,
            marble_visibility=loop_state.marble_visibility,
            marble_to_butterfly=loop_state.marble_to_butterfly,
            marble_dissolve=loop_state.marble_dissolve,
            marble_fade=loop_state.marble_fade,
            marble_scale=CONFIG.MARBLE_SCALE,
            marble_speed=CONFIG.MARBLE_SPEED,
            marble_warp_strength=CONFIG.MARBLE_WARP_STRENGTH,
            marble_intensity=CONFIG.MARBLE_INTENSITY,
            marble_alpha=CONFIG.MARBLE_ALPHA,
            marble_color=CONFIG.MARBLE_COLOR,
            marble_secondary_scale=CONFIG.MARBLE_SECONDARY_SCALE,
            marble_secondary_speed=CONFIG.MARBLE_SECONDARY_SPEED,
            marble_to_butterfly_attraction=CONFIG.MARBLE_TO_BUTTERFLY_ATTRACTION,
            marble_edge_reveal=CONFIG.MARBLE_EDGE_REVEAL,
            butterfly_to_marble_dissolve=CONFIG.BUTTERFLY_TO_MARBLE_DISSOLVE,
            marble_fade_out=CONFIG.MARBLE_FADE_OUT,
            enable_fracture_layer=CONFIG.ENABLE_FRACTURE_LAYER,
            fracture_visibility=loop_state.fracture_visibility,
            fracture_emergence=loop_state.fracture_emergence,
            fracture_dissolution=loop_state.fracture_dissolution,
            fracture_intensity=CONFIG.FRACTURE_INTENSITY,
            fracture_alpha=CONFIG.FRACTURE_ALPHA,
            fracture_line_thickness=CONFIG.FRACTURE_LINE_THICKNESS,
            fracture_scale=CONFIG.FRACTURE_SCALE,
            fracture_color_palette=CONFIG.FRACTURE_COLOR_PALETTE,
            fracture_emergence_boost=CONFIG.FRACTURE_EMERGENCE_BOOST,
            fracture_dissolution_boost=CONFIG.FRACTURE_DISSOLUTION_BOOST,
            fracture_visible_decay=CONFIG.FRACTURE_VISIBLE_DECAY,
            fracture_attraction_to_butterfly=CONFIG.FRACTURE_ATTRACTION_TO_BUTTERFLY,
            fracture_animation_speed=CONFIG.FRACTURE_ANIMATION_SPEED,
            fracture_blend_mode=CONFIG.FRACTURE_BLEND_MODE,
            fracture_edge_bias=CONFIG.FRACTURE_EDGE_BIAS,
            enable_chromatic_code_layer=CONFIG.ENABLE_CHROMATIC_CODE_LAYER,
            chromatic_mercury_to_marble=loop_state.chromatic_mercury_to_marble,
            chromatic_marble_birth=loop_state.chromatic_marble_birth,
            chromatic_emergence=loop_state.chromatic_emergence,
            chromatic_visible=loop_state.chromatic_visible,
            chromatic_dissolution=loop_state.chromatic_dissolution,
            chromatic_attraction=loop_state.chromatic_attraction,
            chromatic_code_intensity=CONFIG.CHROMATIC_CODE_INTENSITY,
            chromatic_code_alpha=CONFIG.CHROMATIC_CODE_ALPHA,
            chromatic_code_scale=CONFIG.CHROMATIC_CODE_SCALE,
            chromatic_code_cell_scale=CONFIG.CHROMATIC_CODE_CELL_SCALE,
            chromatic_code_drift_speed=CONFIG.CHROMATIC_CODE_DRIFT_SPEED,
            chromatic_code_warp_strength=CONFIG.CHROMATIC_CODE_WARP_STRENGTH,
            chromatic_code_color_palette=CONFIG.CHROMATIC_CODE_COLOR_PALETTE,
            chromatic_code_warm_accent_blend=CONFIG.CHROMATIC_CODE_WARM_ACCENT_BLEND,
            chromatic_code_edge_blend=CONFIG.CHROMATIC_CODE_EDGE_BLEND,
            chromatic_code_attraction_to_butterfly=CONFIG.CHROMATIC_CODE_ATTRACTION_TO_BUTTERFLY,
            chromatic_code_in_mercury_to_marble=CONFIG.CHROMATIC_CODE_IN_MERCURY_TO_MARBLE,
            chromatic_code_in_marble_birth=CONFIG.CHROMATIC_CODE_IN_MARBLE_BIRTH,
            chromatic_code_in_emergence=CONFIG.CHROMATIC_CODE_IN_EMERGENCE,
            chromatic_code_in_visible=CONFIG.CHROMATIC_CODE_IN_VISIBLE,
            chromatic_code_in_dissolution=CONFIG.CHROMATIC_CODE_IN_DISSOLUTION,
            enable_warm_accents=CONFIG.ENABLE_WARM_ACCENTS,
            warm_accent_palette=CONFIG.WARM_ACCENT_PALETTE,
            warm_accent_intensity=CONFIG.WARM_ACCENT_INTENSITY,
            warm_accent_alpha=CONFIG.WARM_ACCENT_ALPHA,
            fracture_warm_blend=CONFIG.FRACTURE_WARM_BLEND,
            marble_warm_blend=CONFIG.MARBLE_WARM_BLEND,
            wing_warm_highlight_blend=CONFIG.WING_WARM_HIGHLIGHT_BLEND,
            warm_accent_in_emergence=CONFIG.WARM_ACCENT_IN_EMERGENCE,
            warm_accent_in_visible=CONFIG.WARM_ACCENT_IN_VISIBLE,
            warm_accent_in_dissolution=CONFIG.WARM_ACCENT_IN_DISSOLUTION,
            enable_magenta_accent=CONFIG.ENABLE_MAGENTA_ACCENT,
            magenta_accent_color=CONFIG.MAGENTA_ACCENT_COLOR,
            magenta_accent_boost=CONFIG.MAGENTA_ACCENT_BOOST,
            fracture_magenta_blend=CONFIG.FRACTURE_MAGENTA_BLEND,
            chromatic_code_magenta_blend=CONFIG.CHROMATIC_CODE_MAGENTA_BLEND,
            magenta_accent_in_visible=CONFIG.MAGENTA_ACCENT_IN_VISIBLE,
            magenta_accent_in_transition=CONFIG.MAGENTA_ACCENT_IN_TRANSITION,
            enable_prism_flash=CONFIG.ENABLE_PRISM_FLASH,
            prism_flash=loop_state.prism_flash,
            prism_flash_intensity=CONFIG.PRISM_FLASH_INTENSITY,
            prism_flash_alpha=CONFIG.PRISM_FLASH_ALPHA,
            prism_flash_color=CONFIG.PRISM_FLASH_COLOR,
            prism_flash_width=CONFIG.PRISM_FLASH_WIDTH,
            prism_flash_refraction_boost=CONFIG.PRISM_FLASH_REFRACTION_BOOST,
            prism_flash_fade_speed=CONFIG.PRISM_FLASH_FADE_SPEED,
            wing_color_mode=CONFIG.wing_color_mode,
            wing_palette=(
                CONFIG.wing_gradient_dark,
                CONFIG.wing_gradient_mid,
                CONFIG.wing_gradient_light,
            ),
            recolor_strength=CONFIG.recolor_strength,
            structural_shimmer_strength=CONFIG.structural_shimmer_strength,
            structural_shimmer_color=CONFIG.structural_shimmer_color,
            cyan_highlight_band_strength=CONFIG.cyan_highlight_band_strength,
            pose_width_ratios=CONFIG.pose_width_ratios,
            pose_color_profiles=CONFIG.pose_color_profiles,
            drift_x_amplitude=CONFIG.drift_x_amplitude,
            drift_y_amplitude=CONFIG.drift_y_amplitude,
            drift_x_period_seconds=CONFIG.drift_x_period_seconds,
            drift_y_period_seconds=CONFIG.drift_y_period_seconds,
            flap_bob_amplitude=CONFIG.flap_bob_amplitude,
            rotation_amplitude_degrees=CONFIG.rotation_amplitude_degrees,
            rotation_period_seconds=CONFIG.rotation_period_seconds,
            flap_brightness_strength=CONFIG.flap_brightness_strength,
            asymmetry_strength=CONFIG.asymmetry_strength,
            highlight_drift_strength=CONFIG.highlight_drift_strength,
            cycle_progress=pose.cycle_progress,
            pose_progress=pose.pose_progress,
            now=t,
        ))

    CONFIG.docs_dir.mkdir(parents=True, exist_ok=True)
    output_path = CONFIG.docs_dir / "morpho_preview_128.gif"
    rendered[0].save(
        output_path,
        save_all=True,
        append_images=rendered[1:],
        duration=round(1000 / export_fps),
        loop=0,
    )
    print(f"wrote {output_path}")


if __name__ == "__main__":
    main()
