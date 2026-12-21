import random
import pygame
from game.core.settings import BLOCK_SIZE, WORLD_WIDTH, WORLD_HEIGHT, SPAWN_RADIUS
from game.world.terrain import WATER, STONE, SAND
from game.world.map import Map
from game.world.biome import generate_biomes

class World:
    def __init__(self, seed=42):
        self._map = Map(WORLD_WIDTH, WORLD_HEIGHT, seed=seed)
        self._biomes = generate_biomes(self._map, WORLD_WIDTH, WORLD_HEIGHT, seed=seed)

    def size_px(self):
        # Returns the size of the world in pixels
        return pygame.Vector2(WORLD_WIDTH * BLOCK_SIZE, WORLD_HEIGHT * BLOCK_SIZE)

    def find_spawn(self):
        # Finds a random spawn point in the center of the world that is not colliding with solid terrain
        cx, cy = WORLD_WIDTH // 2, WORLD_HEIGHT // 2
        spots = [pygame.Vector2(x + 0.5, y + 0.5) * BLOCK_SIZE
                for x in range(cx - SPAWN_RADIUS, cx + SPAWN_RADIUS)
                for y in range(cy - SPAWN_RADIUS, cy + SPAWN_RADIUS)]
        free = [p for p in spots if not self.collides(p)]
        return random.choice(free) if free else self.size_px() / 2

    def collides(self, pos, r=10):
            # Checks if a circle at pos with radius r collides with any solid tiles
            xs = range(int(pos.x - r) // BLOCK_SIZE, int(pos.x + r - 1) // BLOCK_SIZE + 1)
            ys = range(int(pos.y - r) // BLOCK_SIZE, int(pos.y + r - 1) // BLOCK_SIZE + 1)
            tiles = (self._map.get_tile(x, y) for y in ys for x in xs)
            return any(t is None or t._solid for t in tiles)

    def draw(self, screen, camera):
            # Draws the world to the screen, based on the camera's offset
            self._map.draw(screen, camera)
