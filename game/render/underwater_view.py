# The darkness, glowing lights, bubbles and surfacing bar when you're under water

import math
import random
import pygame
from game.config.game import GAME
from game.core.settings import BLOCK_SIZE

class UnderwaterView:
    def __init__(self) -> None:
        self._wash: pygame.Surface | None = None  # reused full-screen color layer
        # Each bubble is [x, y, speed] as fractions of the screen
        self._bubbles: list[list[float]] = [[random.random(), random.random(), random.uniform(0.03, 0.09)]
                                            for _ in range(GAME.underwater.bubbles)]
        self._glows: dict[tuple[int, tuple[int, int, int]], pygame.Surface] = {}
        self._font: pygame.font.Font = pygame.font.Font(None, 26)

    def _tint(self, depth: float, night: float) -> list[int]:
        config = GAME.underwater
        # Square root: most of the color change happens in the first meters
        share = math.sqrt(min(1.0, depth / config.tint_full_depth))
        light = 1 - config.night_dim * night
        return [int((a + (b - a) * share) * light) for a, b in zip(config.shallow_tint, config.deep_tint)]

    def _glow(self, radius: int, color: tuple[int, int, int]) -> pygame.Surface:
        # Circles from the dim edge to the bright middle, made once per size and color
        key = (radius, color)
        if key not in self._glows:
            glow = pygame.Surface((radius * 2, radius * 2))
            for r in range(radius, 0, -3):
                share = min(1.0, (1 - r / radius) * 1.6)
                pygame.draw.circle(glow, [int(c * share) for c in color], (radius, radius), r)
            self._glows[key] = glow
        return self._glows[key]

    def draw(self, screen: pygame.Surface, depth: float, night: float, dt: float,
             lights: list, diver: tuple[float, float]) -> None:
        # Darkness first, brightened around lights, then applied to the screen once
        if self._wash is None or self._wash.get_size() != screen.get_size():
            self._wash = pygame.Surface(screen.get_size()).convert()
        self._wash.fill(self._tint(depth, night))
        config = GAME.underwater
        own = (diver, int(config.diver_light_tiles * BLOCK_SIZE), config.diver_light)
        for spot, radius, color in [*lights, own]:
            if radius > 0:
                glow = self._glow(radius, color)
                self._wash.blit(glow, glow.get_rect(center=(int(spot[0]), int(spot[1]))),
                                special_flags=pygame.BLEND_RGB_MAX)
        screen.blit(self._wash, (0, 0), special_flags=pygame.BLEND_RGB_MULT)

        width, height = screen.get_size()
        for bubble in self._bubbles:
            bubble[1] = (bubble[1] - bubble[2] * dt) % 1
            x = bubble[0] * width + math.sin(bubble[1] * 40) * 4
            pygame.draw.circle(screen, (150, 190, 215), (x, bubble[1] * height), 2, 1)

    def draw_prompt(self, screen: pygame.Surface, text: str, progress: float | None = None) -> None:
        # Bottom-right corner, with a bar underneath while surfacing
        width, height = screen.get_size()
        bottom = height - (10 if width >= 900 else 70)  # clear the hotbar on narrow windows
        if progress is not None:
            bar = pygame.Rect(width - 210, bottom - 10, 200, 10)
            screen.fill((25, 25, 25), bar)
            screen.fill((90, 180, 235), (bar.x, bar.y, int(bar.width * progress), bar.height))
            bottom = bar.top - 4
        label = self._font.render(text, True, "white", "black")
        screen.blit(label, label.get_rect(bottomright=(width - 10, bottom)))