# Decides what each terrain looks like. Game logic never needs to know.

import os
import pygame
from game.core.settings import BLOCK_SIZE
from game.world.terrain import Terrain

TILE_FOLDER = os.path.join("assets", "tiles")

class TileSet:
    def __init__(self):
        self._cache: dict = {}  # (name, height) -> finished tile image

    def frames(self, terrain: Terrain):
        # All images for a terrain: name_0, name_1... or just one if not animated
        name = terrain.get_name().replace(" ", "_")
        if name not in self._cache:
            images = []
            while os.path.exists(path := os.path.join(TILE_FOLDER, f"{name}_{len(images)}.png")):
                images.append(pygame.transform.scale(
                    pygame.image.load(path).convert(), (BLOCK_SIZE, BLOCK_SIZE)))
            self._cache[name] = images or [self._base(terrain)]
        return self._cache[name]

    def get(self, terrain: Terrain, height: int, frame: int = 0):
        images = self.frames(terrain)
        key = (terrain.get_name(), height, frame % len(images))
        if key not in self._cache:
            self._cache[key] = self._shade(images[key[2]], height)
        return self._cache[key]

    def _base(self, terrain: Terrain):
        path = os.path.join(TILE_FOLDER, terrain.get_name().replace(" ", "_") + ".png")
        if os.path.exists(path):
            image = pygame.image.load(path).convert()
            return pygame.transform.scale(image, (BLOCK_SIZE, BLOCK_SIZE))
        image = pygame.Surface((BLOCK_SIZE, BLOCK_SIZE)).convert()
        image.fill(terrain.get_color())
        return image

    def _shade(self, image: pygame.Surface, height: int):
        # Higher ground is lighter. Works for colors and pixel art alike.
        shade = min(1.2, 0.8 + 0.008 * height)
        result = image.copy()
        if shade < 1:
            result.fill([int(255 * shade)] * 3, special_flags=pygame.BLEND_RGB_MULT)
        elif shade > 1:
            extra = image.copy()
            extra.fill([int(255 * (shade - 1))] * 3, special_flags=pygame.BLEND_RGB_MULT)
            result.blit(extra, (0, 0), special_flags=pygame.BLEND_RGB_ADD)
        return result