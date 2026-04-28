from PIL import Image


class PreviewOutput:
    """Pygame-based PC preview output.

    The renderer produces 128x128 RGB frames. This output scales them up for
    desktop viewing without changing the actual LED-resolution frame.
    """

    def __init__(self, width: int, height: int, scale: int = 4, title: str = "Morpho LED Preview"):
        import pygame

        self.pygame = pygame
        self.scale = scale
        pygame.init()
        self.screen = pygame.display.set_mode((width * scale, height * scale))
        pygame.display.set_caption(title)
        self.clock = pygame.time.Clock()
        self.running = True

    def show(self, frame: Image.Image, fps: int = 12) -> bool:
        pygame = self.pygame
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                self.running = False
            elif event.type == pygame.KEYDOWN and event.key in (pygame.K_ESCAPE, pygame.K_q):
                self.running = False

        if not self.running:
            return False

        surf = pygame.image.fromstring(frame.tobytes(), frame.size, "RGB")
        if self.scale != 1:
            surf = pygame.transform.scale(surf, (frame.width * self.scale, frame.height * self.scale))
        self.screen.blit(surf, (0, 0))
        pygame.display.flip()
        self.clock.tick(fps)
        return True

    def close(self) -> None:
        self.pygame.quit()
