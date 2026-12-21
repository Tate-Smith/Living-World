import pygame
from game.core.settings import BLOCK_SIZE
from game.world.terrain import GRASS, WATER, STONE, SAND

class Map:
    def __init__(self, width, height):
        self._width : int = width
        self._height : int = height
        # Set everything to grass by default. Procedural generation will replace this later.
        self._tiles = [[GRASS for _ in range(width)] for _ in range(height)]

    def in_bounds(self, x, y):
        # Returns True if the given coordinates are within the bounds of the map
        return 0 <= x < self._width and 0 <= y < self._height

    def get_tile(self, x, y):
        # Returns the terrain at the given coordinates, or None if out of bounds
        if self.in_bounds(x, y):
            return self._tiles[y][x]
        return None

    def set(self, x, y, terrain):
        # Sets the terrain at the given coordinates, if in bounds
        if self.in_bounds(x, y):
            self._tiles[y][x] = terrain

    def draw(self, screen, camera):
        # Draws the visible portion of the map to the screen, based on the camera's offset
        screen_w, screen_h = screen.get_size()
        ox, oy = int(camera._offset.x), int(camera._offset.y)

        # Determine which tiles are visible on the screen
        first_tile_x = max(0, ox // BLOCK_SIZE)
        first_tile_y = max(0, oy // BLOCK_SIZE)
        last_tile_x = min(self._width, (ox + screen_w) // BLOCK_SIZE + 1)
        last_tile_y = min(self._height, (oy + screen_h) // BLOCK_SIZE + 1)

        # Draw the visible tiles
        for y in range(first_tile_y, last_tile_y):
            for x in range(first_tile_x, last_tile_x):
                rect = pygame.Rect(x * BLOCK_SIZE - ox, y * BLOCK_SIZE - oy, BLOCK_SIZE, BLOCK_SIZE)
                pygame.draw.rect(screen, self._tiles[y][x]._color, rect)