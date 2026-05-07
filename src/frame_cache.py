import hashlib
import time
from pathlib import Path

import numpy as np
from PIL import Image

from animation_timing import sample_loop_state, sample_pose
from led_config import LED_CONFIG as CONFIG, CACHE_FPS
from asset_loader import load_animation_frames
from renderer import render_frame

_CACHE_DIR  = Path(__file__).resolve().parents[1] / 'cache'
_CACHE_NPY  = _CACHE_DIR / 'frames.npy'
_CACHE_HASH = _CACHE_DIR / 'frames.hash'


def _config_hash() -> str:
    h = hashlib.md5()
    h.update(str(CACHE_FPS).encode())
    h.update(str(CONFIG).encode())
    return h.hexdigest()


def cache_is_valid() -> bool:
    if not _CACHE_NPY.exists() or not _CACHE_HASH.exists():
        return False
    return _CACHE_HASH.read_text().strip() == _config_hash()


def save_cache(cache: list) -> None:
    _CACHE_DIR.mkdir(exist_ok=True)
    arr = np.stack([np.array(img) for img in cache], axis=0)
    np.save(_CACHE_NPY, arr)
    _CACHE_HASH.write_text(_config_hash())
    print(f'[morpho] キャッシュ保存完了  {_CACHE_NPY}', flush=True)


def load_cache() -> list:
    print('[morpho] キャッシュ読み込み中...', flush=True)
    arr = np.load(_CACHE_NPY)
    cache = [Image.fromarray(arr[i]) for i in range(len(arr))]
    print(f'[morpho] キャッシュ読み込み完了  {len(cache)}フレーム', flush=True)
    return cache


def render_at_t(frames, t: float):
    """時刻 t（秒）でのフレームをレンダリングして返す。"""
    fake_start = time.monotonic() - t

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
    return render_frame(
        frames,
        pose.pose_index,
        fake_start,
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
        prism_layer_frontmost=CONFIG.PRISM_LAYER_FRONTMOST,
        enable_shatter_transition=CONFIG.ENABLE_SHATTER_TRANSITION,
        shatter_hit=loop_state.shatter_hit,
        shatter_amount=loop_state.shatter_amount,
        shatter_decay=loop_state.shatter_decay,
        shatter_offset_pixels=CONFIG.SHATTER_OFFSET_PIXELS,
        shatter_gap_width=CONFIG.SHATTER_GAP_WIDTH,
        shatter_edge_glow=CONFIG.SHATTER_EDGE_GLOW,
        shatter_prism_color_blend=CONFIG.SHATTER_PRISM_COLOR_BLEND,
        shatter_hit_flash=CONFIG.SHATTER_HIT_FLASH,
        shatter_jitter_pixels=CONFIG.SHATTER_JITTER_PIXELS,
        shatter_darken=CONFIG.SHATTER_DARKEN,
        shatter_leak_alpha=CONFIG.SHATTER_LEAK_ALPHA,
        shatter_leak_intensity=CONFIG.SHATTER_LEAK_INTENSITY,
        shatter_leak_spread=CONFIG.SHATTER_LEAK_SPREAD,
        shatter_crack_erosion=CONFIG.SHATTER_CRACK_EROSION,
        shatter_crack_spread_pixels=CONFIG.SHATTER_CRACK_SPREAD_PIXELS,
        shatter_asymmetry=CONFIG.SHATTER_ASYMMETRY,
        shatter_branch_split=CONFIG.SHATTER_BRANCH_SPLIT,
        shatter_uneven_offset=CONFIG.SHATTER_UNEVEN_OFFSET,
        shatter_radial_burst=CONFIG.SHATTER_RADIAL_BURST,
        shatter_glass_hardness=CONFIG.SHATTER_GLASS_HARDNESS,
        shatter_impact_ring=CONFIG.SHATTER_IMPACT_RING,
        shatter_bevel_shadow=CONFIG.SHATTER_BEVEL_SHADOW,
        shatter_spiderweb_intensity=CONFIG.SHATTER_SPIDERWEB_INTENSITY,
        shatter_web_ring_spacing=CONFIG.SHATTER_WEB_RING_SPACING,
        shatter_web_irregularity=CONFIG.SHATTER_WEB_IRREGULARITY,
        shatter_web_lopsidedness=CONFIG.SHATTER_WEB_LOPSIDEDNESS,
        shatter_web_missing_arcs=CONFIG.SHATTER_WEB_MISSING_ARCS,
        shatter_frame_exit_drift=CONFIG.SHATTER_FRAME_EXIT_DRIFT,
        shatter_fragment_tumble=CONFIG.SHATTER_FRAGMENT_TUMBLE,
        shatter_outer_crack_thickness=CONFIG.SHATTER_OUTER_CRACK_THICKNESS,
        shatter_center_micro_cracks=CONFIG.SHATTER_CENTER_MICRO_CRACKS,
        shatter_crack_residue_after_exit=CONFIG.SHATTER_CRACK_RESIDUE_AFTER_EXIT,
    )


def build_frame_cache(frames) -> list:
    """1ループ分のフレームを事前生成してリストで返す。"""
    total = int(CONFIG.LOOP_TOTAL_DURATION_SEC * CACHE_FPS)
    cache = []

    print(f'[morpho] キャッシュ生成中... {total}フレーム (FPS={CACHE_FPS})', flush=True)
    t0 = time.monotonic()

    for i in range(total):
        t = i / CACHE_FPS
        frame = render_at_t(frames, t)
        cache.append(frame.convert('RGB'))

        if (i + 1) % 10 == 0:
            done = i + 1
            elapsed_gen = time.monotonic() - t0
            remaining = (total - done) * (elapsed_gen / done)
            print(
                f'  {done}/{total}  残り約{remaining:.0f}秒',
                end='\r', flush=True,
            )

    print(f'\n[morpho] キャッシュ完了  ({time.monotonic() - t0:.1f}秒)', flush=True)
    save_cache(cache)
    return cache
