# Draws the part of the overview picture around the player

import numpy as np
import pygame

SCREEN_SIZE = 220              # minimap width and height on screen
ZOOMS = [32, 64, 96, 128, 256]  # overview pixels shown: about 310, 625 and 940 tiles

class Minimap:
    def __init__(self, colors: np.ndarray):
        # swapaxes because pygame expects (x, y) order
        self._image = pygame.surfarray.make_surface(colors.swapaxes(0, 1)).convert()
        self._size: int = self._image.get_width()
        self._zoom: int = 2  # position in ZOOMS
        self._visible: bool = True

    def zoom(self, step: int):
        # -1 = closer, +1 = farther out
        self._zoom = max(0, min(len(ZOOMS) - 1, self._zoom + step))

    def toggle(self):
        self._visible = not self._visible

    def draw(self, screen: pygame.Surface, pos: pygame.Vector2, world_size: pygame.Vector2):
        if not self._visible:
            return
        view = min(ZOOMS[self._zoom], self._size)
        # Top-left corner of the area to show, with the player in the middle
        left = int(pos.x / world_size.x * self._size) - view // 2
        top = int(pos.y / world_size.y * self._size) - view // 2

        # Paste neighboring copies of the world too, so it wraps at the edges
        crop = pygame.Surface((view, view))
        for i in (-1, 0, 1):
            for j in (-1, 0, 1):
                crop.blit(self._image, (i * self._size - left, j * self._size - top))

        x, y = screen.get_width() - SCREEN_SIZE - 10, 10
        screen.blit(pygame.transform.scale(crop, (SCREEN_SIZE, SCREEN_SIZE)), (x, y))
        pygame.draw.rect(screen, "black", (x, y, SCREEN_SIZE, SCREEN_SIZE), 2)
        center = (x + SCREEN_SIZE // 2, y + SCREEN_SIZE // 2)  # you are here
        pygame.draw.circle(screen, "white", center, 5)
        pygame.draw.circle(screen, "red", center, 3)