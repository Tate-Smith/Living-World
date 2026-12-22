import pygame
import random
from game.core.settings import BLOCK_SIZE, CHUNKS_PER_FRAME, CHUNK_SIZE
from game.world.terrain import Terrain, GRASS
from game.core.camera import Camera
from game.world.biome import make_biome_seeds, biome_at
from game.world.chunk import Chunk

CHUNK_PX = CHUNK_SIZE * BLOCK_SIZE  # width of a chunk in pixels
EDGE = (40, 30, 20)                 # color of ledge edges
HEIGHT_CELL = 3                     # tiles between random height points
HEIGHT_LEVELS = 6                   # heights run from 0 to 5

class Map:
    def __init__(self, width : int, height : int, seed : int):
        self._width = width
        self._height = height
        self._seed = seed
        self._biome_seeds = make_biome_seeds(width, height, seed=seed)
        self._chunks : dict = {}

    def in_bounds(self, x : int, y : int):
        # Returns True if the given coordinates are within the bounds of the map
        return 0 <= x < self._width and 0 <= y < self._height

    def get_tile(self, x : int, y : int):
        # Returns the terrain at the given coordinates, or None if out of bounds
        if not self.in_bounds(x, y):
            return None
        chunk = self._get_chunk(x // CHUNK_SIZE, y // CHUNK_SIZE)
        return chunk.get_tiles()[y % CHUNK_SIZE][x % CHUNK_SIZE]

    def get_height(self, x : int, y : int):
        # Returns the height at the given coordinates, or None if out of bounds
        if not self.in_bounds(x, y):
            return None
        chunk = self._get_chunk(x // CHUNK_SIZE, y // CHUNK_SIZE)
        return chunk.get_heights()[y % CHUNK_SIZE + 1][x % CHUNK_SIZE + 1]

    def set(self, x : int, y : int, terrain : Terrain):
        # Sets the terrain at the given coordinates, if in bounds
        if self.in_bounds(x, y):
            self._tiles[y][x] = terrain

    def _get_chunk(self, cx : int, cy : int):
        # Returns a loaded chunk, generates one first if needed
        chunk : Chunk = self._chunks.get((cx, cy))
        if chunk is None:
            chunk = self._chunks[cx, cy] = self._generate_chunk(cx, cy)
        return chunk

    def _chunk_range(self, view_size : tuple, camera : Camera, margin : int = 0):
        # Chunk columns and rows on screen, widened by `margin` chunks on every side
        offset = camera.get_offset()
        ox, oy = int(offset.x), int(offset.y)
        columns = range(max(0, ox // CHUNK_PX - margin), min(self._width // CHUNK_SIZE, (ox + view_size[0] - 1) // CHUNK_PX + 1 + margin))
        rows = range(max(0, oy // CHUNK_PX - margin), min(self._height // CHUNK_SIZE, (oy + view_size[1] - 1) // CHUNK_PX + 1 + margin))
        return columns, rows

    def update(self, view_size : tuple, camera : Camera):
        # Keeps the chunks on screen plus one ring around them
        columns, rows = self._chunk_range(view_size, camera, margin=1)

        # Unload everything else (list() lets us delete while looping)
        for cx, cy in list(self._chunks):
            if cx not in columns or cy not in rows:
                del self._chunks[cx, cy]

        # Prepare missing chunks before they're visible
        budget = CHUNKS_PER_FRAME
        for cy in rows:
            for cx in columns:
                if budget == 0:
                    return
                chunk = self._get_chunk(cx, cy)
                if chunk.get_surface() is None:
                    chunk.set_surface(self._render_chunk(chunk))
                    budget -= 1

    def _generate_chunk(self, cx : int, cy : int):
        x0, y0 = cx * CHUNK_SIZE, cy * CHUNK_SIZE  # top-left tile of the chunk
        # Seeding from the position means a chunk always comes back the same
        rng = random.Random(f"{self._seed}:{cx}:{cy}")
        tiles = [[biome_at(x, y, self._biome_seeds).random_terrain(rng) for x in range(x0, x0 + CHUNK_SIZE)] for y in range(y0, y0 + CHUNK_SIZE)]

        points : dict = {}  # random height points used by this chunk

        def point(gx, gy):
            # Seeded by position, so neighboring chunks agree on shared point
            if (gx, gy) not in points:
                points[gx, gy] = random.Random(f"{self._seed}:h:{gx}:{gy}").random()
            return points[gx, gy]

        def height_at(x, y):
            # Blend the four surrounding height points
            gx, tx = x // HEIGHT_CELL, (x % HEIGHT_CELL) / HEIGHT_CELL
            gy, ty = y // HEIGHT_CELL, (y % HEIGHT_CELL) / HEIGHT_CELL
            top = point(gx, gy) * (1 - tx) + point(gx + 1, gy) * tx
            bottom = point(gx, gy + 1) * (1 - tx) + point(gx + 1, gy + 1) * tx
            return int((top * (1 - ty) + bottom * ty) * HEIGHT_LEVELS)

        # One extra tile on every side, for edges along the chunk border
        heights = [[height_at(x, y) for x in range(x0 - 1, x0 + CHUNK_SIZE + 1)] for y in range(y0 - 1, y0 + CHUNK_SIZE + 1)]
        return Chunk(tiles, heights)

    def _render_chunk(self, chunk : Chunk):
        # Draws all of a chunk's tiles onto one image
        surface = pygame.Surface((CHUNK_PX, CHUNK_PX)).convert()
        h_grid = chunk.get_heights()
        for y in range(CHUNK_SIZE):
            for x in range(CHUNK_SIZE):
                rect = pygame.Rect(x * BLOCK_SIZE, y * BLOCK_SIZE, BLOCK_SIZE, BLOCK_SIZE)
                hx, hy = x + 1, y + 1  # position in the bordered height grid
                h = h_grid[hy][hx]

                shade = 0.55 + 0.09 * h  # low = dark, high = light
                surface.fill([int(c * shade) for c in chunk.get_tiles()[y][x].get_color()], rect)

                # Bottom edge (thicker for a bigger drop)
                drop = h - h_grid[hy + 1][hx]
                if drop > 0:
                    thickness = 12 if drop > 1 else 4
                    surface.fill(EDGE, (rect.x, rect.bottom - thickness, BLOCK_SIZE, thickness))
                # Thin edges above, left and right
                if h_grid[hy - 1][hx] < h:
                    surface.fill(EDGE, (rect.x, rect.y, BLOCK_SIZE, 2))
                if h_grid[hy][hx - 1] < h:
                    surface.fill(EDGE, (rect.x, rect.y, 2, BLOCK_SIZE))
                if h_grid[hy][hx + 1] < h:
                    surface.fill(EDGE, (rect.right - 2, rect.y, 2, BLOCK_SIZE))
        return surface

    def draw(self, screen : pygame.Surface, camera : Camera):
        # Draws only the chunks on screen
        columns, rows = self._chunk_range(screen.get_size(), camera)
        offset = camera.get_offset()
        ox, oy = int(offset.x), int(offset.y)

        for cy in rows:
            for cx in columns:
                chunk = self._get_chunk(cx, cy)
                if chunk.get_surface() is None:  # not prepared yet, so do it now
                    chunk.set_surface(self._render_chunk(chunk))
                screen.blit(chunk.get_surface(), (cx * CHUNK_PX - ox, cy * CHUNK_PX - oy))

    def draw_debug(self, screen : pygame.Surface, camera : Camera):
        # Small map of the chunks around you, in the top-right corner
        cell, around = 16, 3  # square size in pixels, extra chunks shown on each side
        columns, rows = self._chunk_range(screen.get_size(), camera, margin=around)
        left = screen.get_width() - len(columns) * cell - 10
        top = 10
        now = pygame.time.get_ticks()

        for j, cy in enumerate(rows):
            for i, cx in enumerate(columns):
                chunk = self._chunks.get((cx, cy))  # .get() doesn't load anything
                if chunk is None:
                    color = (60, 60, 60)        # gray: not loaded
                elif now - chunk.get_loaded_at() < 500:
                    color = (0, 220, 255)       # cyan: just loaded
                elif chunk.get_surface() is None:
                    color = (240, 200, 0)       # yellow: data only, not drawn yet
                else:
                    color = (0, 170, 70)        # green: ready
                screen.fill(color, (left + i * cell, top + j * cell, cell - 1, cell - 1))

        # White box showing what your screen covers
        offset = camera.get_offset()
        w, h = screen.get_size()
        view = pygame.Rect(left + (offset.x / CHUNK_PX - columns.start) * cell,
                           top + (offset.y / CHUNK_PX - rows.start) * cell,
                           w / CHUNK_PX * cell, h / CHUNK_PX * cell)
        pygame.draw.rect(screen, "white", view, 2)

    def chunk_stats(self):
        # Returns (chunks loaded, chunks drawn, approximate image memory in MB)
        drawn = sum(1 for chunk in self._chunks.values() if chunk.get_surface() is not None)
        memory_mb = drawn * CHUNK_PX * CHUNK_PX * 4 / 1_000_000  # 4 bytes per pixel
        return len(self._chunks), drawn, memory_mb