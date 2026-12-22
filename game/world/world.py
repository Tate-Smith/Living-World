import random
import pygame
from game.core.settings import BLOCK_SIZE, CHUNK_SIZE, WORLD_WIDTH, WORLD_HEIGHT, SPAWN_RADIUS
from game.world.map import Map
from game.world.terrain import Terrain
from game.core.camera import Camera

class World:
    def __init__(self, seed=42):
        self._map = Map(WORLD_WIDTH, WORLD_HEIGHT, seed=seed)

    def size_px(self):
        # Returns the size of the world in pixels
        return pygame.Vector2(WORLD_WIDTH * BLOCK_SIZE, WORLD_HEIGHT * BLOCK_SIZE)

    def find_spawn(self):
        # Finds a random spawn point in the center of the world that is not colliding with solid terrain
        cx, cy = WORLD_WIDTH // 2, WORLD_HEIGHT // 2
        spots : list = [pygame.Vector2(x + 0.5, y + 0.5) * BLOCK_SIZE
                for x in range(cx - SPAWN_RADIUS, cx + SPAWN_RADIUS)
                for y in range(cy - SPAWN_RADIUS, cy + SPAWN_RADIUS)]
        free : list = [p for p in spots if not self.collides(p, r=16)]
        return random.choice(free) if free else self.size_px() / 2

    def can_move(self, old_pos : pygame.Vector2, new_pos : pygame.Vector2, r : int):
        # Checks if the player can move from old_pos to new_pos without colliding with solid terrain, and if climbing is allowed
        if self.collides(new_pos, r):
            return False
        
        climb : int = self._ground_height(new_pos, r) - self._ground_height(old_pos, r)
        return climb <= 1  # step up 1 level automatically, never 2 or more

    def _ground_height(self, pos : pygame.Vector2, r : int):
        # The highest tile under any part of the player
        xs : int = range(int(pos.x - r) // BLOCK_SIZE, int(pos.x + r - 1) // BLOCK_SIZE + 1)
        ys : int = range(int(pos.y - r) // BLOCK_SIZE, int(pos.y + r - 1) // BLOCK_SIZE + 1)
        return max(self._map.get_height(x, y) for y in ys for x in xs)

    def speed_at(self, pos : pygame.Vector2):
        # Returns the movement speed modifier at the given position, based on the terrain type
        tile : Terrain = self._map.get_tile(int(pos.x) // BLOCK_SIZE, int(pos.y) // BLOCK_SIZE)
        return tile.get_speed() if tile else 1.0

    def collides(self, pos : pygame.Vector2, r : int =10):
            # Checks if the player at position pos with radius r collides with any solid terrain
            xs : int = range(int(pos.x - r) // BLOCK_SIZE, int(pos.x + r - 1) // BLOCK_SIZE + 1)
            ys : int = range(int(pos.y - r) // BLOCK_SIZE, int(pos.y + r - 1) // BLOCK_SIZE + 1)

            tiles : list = (self._map.get_tile(x, y) for y in ys for x in xs)

            return any(t is None or t.get_solid() for t in tiles)    
    
    def draw(self, screen : pygame.surface, camera : Camera):
            # Draws the world to the screen, based on the camera's offset
            self._map.draw(screen, camera)

    def update(self, view_size : tuple, camera : Camera) :
        # Loads and unloads chunks as the camera moves
        self._map.update(view_size=view_size, camera=camera)

    def draw_debug(self, screen : pygame.Surface, camera : Camera):
        self._map.draw_debug(screen, camera)

    def debug_info(self, pos : pygame.Vector2):
        tile_x, tile_y = int(pos.x // BLOCK_SIZE), int(pos.y // BLOCK_SIZE)
        tile = self._map.get_tile(tile_x, tile_y)
        loaded, drawn, memory_mb = self._map.chunk_stats()

        # Flip the chunk's y so it increases going up, like your coordinates
        chunk_x = tile_x // CHUNK_SIZE
        chunk_y = WORLD_HEIGHT // CHUNK_SIZE - 1 - tile_y // CHUNK_SIZE

        return [
            f"Chunk: {chunk_x}, {chunk_y}",
            f"Chunks loaded: {loaded} ({drawn} drawn)",
            f"Chunk image memory: {memory_mb:.0f} MB",
            f"Terrain: {tile._name}",
            f"Terrain speed: {tile.get_speed():.0%}",
            f"Height: {self._map.get_height(tile_x, tile_y)}",
        ]
