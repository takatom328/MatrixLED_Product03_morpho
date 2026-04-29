"""キャッシュを事前生成してディスクに保存する。"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))

from asset_loader import load_animation_frames
from led_config import LED_CONFIG as CONFIG
from frame_cache import build_frame_cache, cache_is_valid

def main():
    if cache_is_valid():
        print('[morpho] キャッシュは最新です。スキップします。', flush=True)
        return
    frames = load_animation_frames(
        CONFIG.frame_dir,
        (CONFIG.width, CONFIG.height),
        CONFIG.frame_names,
    )
    build_frame_cache(frames)

if __name__ == '__main__':
    main()
