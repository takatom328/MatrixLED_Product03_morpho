from pathlib import Path
from PIL import Image


def _preferred_frame_path(frame_dir: Path, frame_name: str, size: tuple[int, int]) -> Path:
    """Prefer size-specific prepared frames, then fall back to the base file."""
    path = frame_dir / frame_name
    sized_path = path.with_name(f"{path.stem}_{size[0]}.png")
    if sized_path.exists():
        return sized_path
    return path


def _discover_frame_paths(frame_dir: Path, size: tuple[int, int]) -> list[Path]:
    sized_paths = sorted(frame_dir.glob(f"morpho_*_{size[0]}.png"))
    if sized_paths:
        return sized_paths
    return sorted(path for path in frame_dir.glob("morpho_*.png") if not path.stem.endswith(f"_{size[0]}"))


def load_animation_frames(
    frame_dir: Path,
    size: tuple[int, int],
    frame_names: tuple[str, ...] = (),
) -> list[Image.Image]:
    """Load RGBA animation frames in the intended loop order.

    When frame_names are provided, the order is explicit:
    open -> half_down -> closed -> half_up. For each name, a size-specific
    prepared file such as `morpho_000_open_128.png` is preferred when present.
    """
    if frame_names:
        paths = [_preferred_frame_path(frame_dir, frame_name, size) for frame_name in frame_names]
        missing = [path.name for path in paths if not path.exists()]
        if missing:
            expected = ", ".join(missing)
            raise FileNotFoundError(f"Missing animation frame(s) in {frame_dir}: {expected}")
    else:
        paths = _discover_frame_paths(frame_dir, size)

    if not paths:
        raise FileNotFoundError(f"No morpho animation frames found in {frame_dir}")

    frames: list[Image.Image] = []
    for path in paths:
        img = Image.open(path).convert("RGBA")
        if img.size != size:
            img = img.resize(size, Image.Resampling.LANCZOS)
        frames.append(img)
    return frames
