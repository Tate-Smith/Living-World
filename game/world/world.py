import pygame
from game.core.settings import BLOCK_SIZE, WORLD_WIDTH, WORLD_HEIGHT
from game.world.terrain import WATER, STONE, SAND
from game.world.map import Map

class World:
    def __init__(self):
        self._map = Map(WORLD_WIDTH, WORLD_HEIGHT)
        self._build_test_world()

    def size_px(self):
        # Returns the size of the world in pixels
        return pygame.Vector2(WORLD_WIDTH * BLOCK_SIZE, WORLD_HEIGHT * BLOCK_SIZE)

    def _build_test_world(self):
        # Hand-placed blocks so there's something to look at.
        # Procedural generation replaces this later.
        for x in range(5, 12):
            for y in range(5, 10):
                self._map.set(x, y, WATER)
        for x in range(4, 13):
            self._map.set(x, 10, SAND)
        for x in range(20, 26):
            for y in range(12, 18):
                self._map.set(x, y, STONE)

    def draw(self, screen, camera):
            # Draws the world to the screen, based on the camera's offset
            self._map.draw(screen, camera)
