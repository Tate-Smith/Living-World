# Darkness with pools of light in it, used underwater, in caves and at night

import pygame

class LightMask:
    def __init__(self) -> None:
        self._shade: pygame.Surface | None = None  # reused full-screen layer
        self._glows: dict[tuple[int, tuple[int, ...]], pygame.Surface] = {}

    def _glow(self, radius: int, color: tuple[int, ...]) -> pygame.Surface:
        # Circles from the dim edge to the bright middle, made once per size and color
        key = (radius, color)
        if key not in self._glows:
            glow = pygame.Surface((radius * 2, radius * 2))
            for r in range(radius, 0, -3):
                share = min(1.0, (1 - r / radius) * 1.6)
                pygame.draw.circle(glow, [int(c * share) for c in color], (radius, radius), r)
            self._glows[key] = glow
        return self._glows[key]

    def apply(self, screen: pygame.Surface, tint: tuple[int, ...] | list[int], lights: list) -> None:
        # lights: (screen position, radius in pixels, color)
        if self._shade is None or self._shade.get_size() != screen.get_size():
            self._shade = pygame.Surface(screen.get_size()).convert()
        self._shade.fill(tint)
        for spot, radius, color in lights:
            if radius > 0:
                glow = self._glow(radius, tuple(color))
                self._shade.blit(glow, glow.get_rect(center=(int(spot[0]), int(spot[1]))), special_flags=pygame.BLEND_RGB_MAX)
        screen.blit(self._shade, (0, 0), special_flags=pygame.BLEND_RGB_MULT)