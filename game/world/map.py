import pygame
import random
from game.core.settings import BLOCK_SIZE
from game.world.terrain import Terrain, GRASS
from game.core.camera import Camera

class Map:
    def __init__(self, width : int, height : int, seed : int):
        self._width = width
        self._height = height
        self._tiles = [[GRASS for _ in range(width)] for _ in range(height)]
        self._generate_heightmap(seed=seed)

    def in_bounds(self, x : int, y : int):
        # Returns True if the given coordinates are within the bounds of the map
        return 0 <= x < self._width and 0 <= y < self._height

    def get_tile(self, x : int, y : int):
        # Returns the terrain at the given coordinates, or None if out of bounds
        if self.in_bounds(x, y):
            return self._tiles[y][x]
        return None

    def get_height(self, x : int, y : int):
        # Returns the height at the given coordinates, or None if out of bounds
        if self.in_bounds(x, y):
            return self._heights[y][x]
        return None

    def set(self, x : int, y : int, terrain : Terrain):
        # Sets the terrain at the given coordinates, if in bounds
        if self.in_bounds(x, y):
            self._tiles[y][x] = terrain

    def _generate_heightmap(self, cell : int =3, levels : int =6, seed : int =42):
        # Generates a heightmap for the map using a simple random algorithm
        rng : random = random.Random(seed)
        coarse : list = [[rng.random() for _ in range(self._width // cell + 2)] for _ in range(self._height // cell + 2)]
        self._heights = []
        # Interpolate the coarse heightmap to fill in the finer grid
        for y in range(self._height):
            # Determine the coarse grid coordinates and interpolation factor for this row
            gy, ty = y // cell, (y % cell) / cell
            row = []
            # Interpolate between the four nearest coarse points to get the height at (x, y)
            for x in range(self._width):
                # Determine the coarse grid coordinates and interpolation factor for this column
                gx, tx = x // cell, (x % cell) / cell
                # Interpolate the heights of the four nearest coarse points
                top : int = coarse[gy][gx] * (1 - tx) + coarse[gy][gx + 1] * tx
                bottom : int = coarse[gy + 1][gx] * (1 - tx) + coarse[gy + 1][gx + 1] * tx
                row.append(int((top * (1 - ty) + bottom * ty) * levels))
            self._heights.append(row)

    def draw(self, screen : pygame.surface, camera : Camera):
        # Draws the visible portion of the map to the screen, based on the camera's offset
        screen_w, screen_h = screen.get_size()
        ox, oy = int(camera.get_offset().x), int(camera.get_offset().y)
        edge : tuple = (40, 30, 20)

        # Determine which tiles are visible on the screen
        first_tile_x : int = max(0, ox // BLOCK_SIZE)
        first_tile_y : int = max(0, oy // BLOCK_SIZE)
        last_tile_x : int= min(self._width, (ox + screen_w) // BLOCK_SIZE + 1)
        last_tile_y : int = min(self._height, (oy + screen_h) // BLOCK_SIZE + 1)

        # Draw the visible tiles
        for y in range(first_tile_y, last_tile_y):
            for x in range(first_tile_x, last_tile_x):
                rect = pygame.Rect(x * BLOCK_SIZE - ox, y * BLOCK_SIZE - oy, BLOCK_SIZE, BLOCK_SIZE)
                # Draw the tile with shading based on its height
                h : int = self._heights[y][x]
                shade : float = 0.55 + 0.09 * h   # low = dark, high = light
                # Fill the tile first, so the ledge edges get drawn on top of it
                color : list = [int(c * shade) for c in self._tiles[y][x].get_color()]
                pygame.draw.rect(screen, color, rect)
                # Draw the tile with shading based on its height
                if y + 1 < self._height and self._heights[y + 1][x] < h:
                    drop : int = h - self._heights[y + 1][x]
                    thickness : int = 12 if drop > 1 else 4
                    pygame.draw.rect(screen, (40, 30, 20), (rect.x, rect.bottom - thickness, BLOCK_SIZE, thickness))
                # Draw dark edges where the ground drops off to the left, right, or above, so it looks like a ledge
                if y > 0 and self._heights[y - 1][x] < h:
                    pygame.draw.rect(screen, edge, (rect.x, rect.y, BLOCK_SIZE, 2))
                if x > 0 and self._heights[y][x - 1] < h:
                    pygame.draw.rect(screen, edge, (rect.x, rect.y, 2, BLOCK_SIZE))
                if x + 1 < self._width and self._heights[y][x + 1] < h:
                    pygame.draw.rect(screen, edge, (rect.right - 2, rect.y, 2, BLOCK_SIZE))