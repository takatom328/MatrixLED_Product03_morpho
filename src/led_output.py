from rgbmatrix import RGBMatrix, RGBMatrixOptions
from PIL import Image


def _make_options() -> RGBMatrixOptions:
    options = RGBMatrixOptions()
    options.hardware_mapping         = 'adafruit-hat'
    options.rows                     = 64
    options.cols                     = 64
    options.chain_length             = 4
    options.parallel                 = 1
    options.pixel_mapper_config      = ''
    options.gpio_slowdown            = 4
    options.disable_hardware_pulsing = True
    options.pwm_bits                 = 11
    options.pwm_dither_bits          = 2
    options.brightness               = 80
    return options


class LedOutput:
    """rpi-rgb-led-matrix output for 128x128 across 4 chained 64x64 panels.

    Physical layout (Z-chain):
      [Chain0: 左上][Chain1: 右上]
      [Chain2: 左下][Chain3: 右下]

    128x128 image is split into 4 quadrants and packed into a 256x64 strip.
    """

    def __init__(self, width: int, height: int):
        self.width = width
        self.height = height
        self.matrix = RGBMatrix(options=_make_options())
        self.canvas = self.matrix.CreateFrameCanvas()

    def show(self, frame: Image.Image, fps: int = 60) -> bool:
        if frame.size != (self.width, self.height):
            frame = frame.resize((self.width, self.height), Image.NEAREST)

        strip = Image.new('RGB', (256, 64))
        strip.paste(frame.crop((  0,  0,  64,  64)), (  0, 0))
        strip.paste(frame.crop(( 64,  0, 128,  64)), ( 64, 0))
        strip.paste(frame.crop((  0, 64,  64, 128)), (128, 0))
        strip.paste(frame.crop(( 64, 64, 128, 128)), (192, 0))

        self.canvas.SetImage(strip)
        self.canvas = self.matrix.SwapOnVSync(self.canvas)
        return True

    def close(self) -> None:
        self.canvas.Clear()
        self.canvas = self.matrix.SwapOnVSync(self.canvas)
