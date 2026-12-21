import pygame
from game.core.settings import BLOCK_SIZE
from game.world.terrain import GRASS, WATER, STONE, SAND

class Map:
    def __init__(self, width, height):
        self._width : int = width
        self._height : int = height
        self._tiles = [[GRASS for _ in range(width)] for _ in range(height)]

    def in_bounds(self, x, y):
        return 0 <= x < self._width and 0 <= y < self._height

    def get_tile(self, x, y):
        if self.in_bounds(x, y):
            return self._tiles[y][x]
        return None

    def set(self, x, y, terrain):
        if self.in_bounds(x, y):
            self._tiles[y][x] = terrain

    def draw(self, screen, camera):
        screen_w, screen_h = screen.get_size()
        ox, oy = int(camera._offset.x), int(camera._offset.y)
        first_tile_x = max(0, ox // BLOCK_SIZE)
        first_tile_y = max(0, oy // BLOCK_SIZE)
        last_tile_x = min(self._width, (ox + screen_w) // BLOCK_SIZE + 1)
        last_tile_y = min(self._height, (oy + screen_h) // BLOCK_SIZE + 1)

        for y in range(first_tile_y, last_tile_y):
            for x in range(first_tile_x, last_tile_x):
                rect = pygame.Rect(x * BLOCK_SIZE - ox, y * BLOCK_SIZE - oy, BLOCK_SIZE, BLOCK_SIZE)
                pygame.draw.rect(screen, self._tiles[y][x]._color, rect)