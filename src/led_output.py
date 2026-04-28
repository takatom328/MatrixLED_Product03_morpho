from PIL import Image


class LedOutput:
    """Placeholder for rpi-rgb-led-matrix output.

    Later, this class can be replaced with code using:
        from rgbmatrix import RGBMatrix, RGBMatrixOptions
    and then sending the PIL image to the matrix.
    """

    def __init__(self, width: int, height: int):
        self.width = width
        self.height = height

    def show(self, frame: Image.Image, fps: int = 12) -> bool:
        # No-op placeholder.
        return True

    def close(self) -> None:
        pass
