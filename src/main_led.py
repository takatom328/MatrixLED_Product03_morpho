import time

from led_config import LED_CONFIG as CONFIG, CACHE_FPS
from asset_loader import load_animation_frames
from frame_cache import build_frame_cache, cache_is_valid, load_cache
from led_output import LedOutput


def main() -> None:
    if cache_is_valid():
        cache = load_cache()
    else:
        frames = load_animation_frames(
            CONFIG.frame_dir,
            (CONFIG.width, CONFIG.height),
            CONFIG.frame_names,
        )
        cache = build_frame_cache(frames)
    output = LedOutput(CONFIG.width, CONFIG.height)

    _REPORT_INTERVAL = 60
    _frame_count = 0
    _t_display_total = 0.0
    _t_loop_prev = time.monotonic()

    start = time.monotonic()
    try:
        while True:
            elapsed = time.monotonic() - start
            idx = int(elapsed * CACHE_FPS) % len(cache)

            _t_display_start = time.monotonic()
            output.show(cache[idx], fps=CACHE_FPS)
            _t_display = time.monotonic() - _t_display_start

            _t_display_total += _t_display
            _frame_count += 1

            if _frame_count % _REPORT_INTERVAL == 0:
                n = _REPORT_INTERVAL
                fps_actual = n / (time.monotonic() - _t_loop_prev)
                print(
                    f'frame={_frame_count:5d} '
                    f'fps={fps_actual:5.1f} '
                    f'display={_t_display_total/n*1000:6.1f}ms',
                    flush=True,
                )
                _t_display_total = 0.0
                _t_loop_prev = time.monotonic()

            next_tick = start + (int(elapsed * CACHE_FPS) + 1) / CACHE_FPS
            sleep_time = next_tick - time.monotonic()
            if sleep_time > 0:
                time.sleep(sleep_time)
    finally:
        output.close()


if __name__ == '__main__':
    main()
