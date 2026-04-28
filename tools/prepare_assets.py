"""Prepare raw generated butterfly images for 128x128 LED preview.

Usage:
    python tools/prepare_assets.py

This script removes the light checkerboard/white background heuristically,
crops the butterfly to a square canvas, and writes 256px and 128px RGBA PNGs.
"""

from pathlib import Path
import numpy as np
from PIL import Image, ImageFilter


PROJECT_ROOT = Path(__file__).resolve().parents[1]
RAW_DIR = PROJECT_ROOT / "assets" / "morpho" / "raw"
FRAME_DIR = PROJECT_ROOT / "assets" / "morpho" / "frames"
MASK_DIR = PROJECT_ROOT / "assets" / "morpho" / "masks"


def remove_light_checker_background(im: Image.Image) -> Image.Image:
    arr = np.asarray(im.convert("RGB")).astype(np.uint8)
    mx = arr.max(axis=2)
    mn = arr.min(axis=2)
    sat = mx - mn

    # Keep saturated blue wing pixels and dark body/edge/antenna pixels.
    mask = ((sat > 18) | (mx < 215)).astype(np.uint8) * 255
    m = Image.fromarray(mask, "L").filter(ImageFilter.MedianFilter(5))
    m = m.filter(ImageFilter.GaussianBlur(1.2))

    a = np.asarray(m).astype(np.float32)
    a = np.clip((a - 30) * 255 / 160, 0, 255).astype(np.uint8)

    out = im.convert("RGBA")
    out.putalpha(Image.fromarray(a, "L"))
    return out


def crop_to_content(im: Image.Image, pad: int = 50) -> Image.Image:
    a = np.asarray(im.getchannel("A"))
    ys, xs = np.where(a > 10)
    if len(xs) == 0:
        return im

    x0, x1 = xs.min(), xs.max()
    y0, y1 = ys.min(), ys.max()

    x0 = max(0, x0 - pad)
    y0 = max(0, y0 - pad)
    x1 = min(im.width - 1, x1 + pad)
    y1 = min(im.height - 1, y1 + pad)

    crop = im.crop((x0, y0, x1 + 1, y1 + 1))
    side = max(crop.size)
    canvas = Image.new("RGBA", (side, side), (0, 0, 0, 0))
    canvas.alpha_composite(crop, ((side - crop.width) // 2, (side - crop.height) // 2))
    return canvas


def main() -> None:
    FRAME_DIR.mkdir(parents=True, exist_ok=True)
    MASK_DIR.mkdir(parents=True, exist_ok=True)

    for src in sorted(RAW_DIR.glob("morpho_*.png")):
        print(f"processing {src.name}")
        im = Image.open(src)
        rgba = remove_light_checker_background(im)
        square = crop_to_content(rgba)

        frame256 = square.resize((256, 256), Image.Resampling.LANCZOS)
        frame128 = square.resize((128, 128), Image.Resampling.LANCZOS)

        frame256.save(FRAME_DIR / src.name)
        frame128.save(FRAME_DIR / src.name.replace(".png", "_128.png"))

        mask = frame256.getchannel("A").point(lambda p: 255 if p > 25 else 0)
        mask_name = src.name.replace("morpho_", "alpha_")
        mask.save(MASK_DIR / mask_name)
        mask.resize((128, 128), Image.Resampling.LANCZOS).save(MASK_DIR / mask_name.replace(".png", "_128.png"))


if __name__ == "__main__":
    main()
