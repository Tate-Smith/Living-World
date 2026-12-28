# Marks the current target and shows what pressing E will do

import pygame
from game.core.settings import BLOCK_SIZE
from game.core.camera import Camera
from game.entities.animal import offset_to
from game.player.interaction import Target

CORNER = 6                  # length of each corner mark, in pixels
MARK_COLOR = (215, 215, 205)
PROMPT_SIZE = 28  # same as the inventory text
PROMPT_FROM_BOTTOM = 56     # pixels, which clears the inventory and message lines

class InteractionView:
    def __init__(self) -> None:
        self._font: pygame.font.Font = pygame.font.Font(None, PROMPT_SIZE)

    def _draw_corners(self, screen: pygame.Surface, box: pygame.Rect) -> None:
        # Two short lines at each corner of the tile
        for x, step_x in ((box.left, 1), (box.right - 1, -1)):
            for y, step_y in ((box.top, 1), (box.bottom - 1, -1)):
                pygame.draw.line(screen, MARK_COLOR, (x, y), (x + step_x * CORNER, y))
                pygame.draw.line(screen, MARK_COLOR, (x, y), (x, y + step_y * CORNER))

    def draw(self, screen: pygame.Surface, camera: Camera, target: Target | None) -> None:
        if target is None:
            return
        middle = pygame.Vector2(screen.get_rect().center)
        center = camera.get_offset() + middle
        place = middle + offset_to(center, target.position)  # works across the world's edge
        box = pygame.Rect(0, 0, BLOCK_SIZE, BLOCK_SIZE)
        box.center = (round(place.x), round(place.y))
        self._draw_corners(screen, box)

        if target.progress > 0:
            bar = pygame.Rect(box.left + 4, box.bottom + 2, box.width - 8, 4)
            screen.fill((25, 25, 25), bar)
            screen.fill((225, 210, 120), (bar.x, bar.y, round(bar.width * target.progress), bar.height))

        text = self._font.render(f"E  {target.label}", True, "white", "black")
        screen.blit(text, (10, screen.get_height() - PROMPT_FROM_BOTTOM))