import math
import numpy as np
import pygame
from game.core.settings import BLOCK_SIZE, CHUNKS_PER_FRAME, CHUNK_SIZE
from game.world.terrain import Terrain
from game.core.camera import Camera
from game.world.chunk import Chunk
from game.world.world_generator import generate, ALL_TERRAINS as TERRAINS
from game.render.tileset import TileSet

CHUNK_PX: int = CHUNK_SIZE * BLOCK_SIZE  # width of a chunk in pixels
EDGE: tuple[int, int, int] = (40, 30, 20)  # color of ledge edges

class Map:
    def __init__(self, width: int, height: int, seed: int):
        self._width = width    # in tiles, a multiple of CHUNK_SIZE
        self._height = height
        self._seed = seed
        self._chunks: dict[tuple[int, int], Chunk] = {}    # loaded chunks only
        self._edits: dict[tuple[int, int], Terrain] = {}   # changes made in play
        self._tileset = TileSet()

    def get_tile(self, x: int, y: int):
        # % wraps coordinates that go past an edge
        x, y = x % self._width, y % self._height
        chunk = self._get_chunk(x // CHUNK_SIZE, y // CHUNK_SIZE)
        return chunk.get_tiles()[y % CHUNK_SIZE][x % CHUNK_SIZE]

    def get_height(self, x: int, y: int):
        # The +1 skips the extra border around the height grid
        x, y = x % self._width, y % self._height
        chunk = self._get_chunk(x // CHUNK_SIZE, y // CHUNK_SIZE)
        return chunk.get_heights()[y % CHUNK_SIZE + 1][x % CHUNK_SIZE + 1]

    def set(self, x: int, y: int, terrain: Terrain):
        # Saved in _edits so the change survives unloading
        x, y = x % self._width, y % self._height
        self._edits[x, y] = terrain
        self._chunks.pop((x // CHUNK_SIZE, y // CHUNK_SIZE), None)  # rebuild it

    def _wrap_chunk(self, cx: int, cy: int):
        return cx % (self._width // CHUNK_SIZE), cy % (self._height // CHUNK_SIZE)

    def _get_chunk(self, cx: int, cy: int):
        # Returns a loaded chunk, generating it first if needed
        key = self._wrap_chunk(cx, cy)
        if key not in self._chunks:
            self._chunks[key] = self._generate_chunk(*key)
        return self._chunks[key]

    def _chunk_range(self, view_size: tuple[int, int], camera: Camera, margin: int = 0):
        # May run past the world edges, so the screen can show across a seam
        offset: pygame.Vector2 = camera.get_offset()
        ox: int = math.floor(offset.x)
        oy: int = math.floor(offset.y)
        columns = range(ox // CHUNK_PX - margin, (ox + view_size[0] - 1) // CHUNK_PX + 1 + margin)
        rows = range(oy // CHUNK_PX - margin, (oy + view_size[1] - 1) // CHUNK_PX + 1 + margin)
        return columns, rows

    def update(self, view_size: tuple[int, int], camera: Camera):
        # Keeps the chunks on screen plus one ring around them
        columns, rows = self._chunk_range(view_size, camera, margin=1)
        wanted: set[tuple[int, int]] = {self._wrap_chunk(cx, cy) for cy in rows for cx in columns}

        for key in list(self._chunks):  # list() lets us delete while looping
            if key not in wanted:
                del self._chunks[key]

        # Draw only a few new chunk images per frame to avoid stutter
        budget: int = CHUNKS_PER_FRAME
        for cy in rows:
            for cx in columns:
                if budget == 0:
                    return
                chunk = self._get_chunk(cx, cy)
                if chunk.get_surface() is None:
                    chunk.set_surface(self._render_chunk(chunk))
                    budget -= 1

    def _generate_chunk(self, cx: int, cy: int):
        x0: int = cx * CHUNK_SIZE  # top-left tile of the chunk
        y0: int = cy * CHUNK_SIZE

        # Every tile in the chunk, plus one extra on each side for ledge edges
        xs, ys = np.meshgrid(np.arange(x0 - 1, x0 + CHUNK_SIZE + 1), np.arange(y0 - 1, y0 + CHUNK_SIZE + 1))
        ids, heights = generate(xs, ys, self._width, self._height, self._seed)

        # Trim the border, then turn ids into Terrain objects
        tiles: list[list[Terrain]] = [[TERRAINS[i] for i in row] for row in ids[1:-1, 1:-1].tolist()]

        # Re-apply any changes made to this chunk earlier
        for (x, y), terrain in self._edits.items():
            if x0 <= x < x0 + CHUNK_SIZE and y0 <= y < y0 + CHUNK_SIZE:
                tiles[y - y0][x - x0] = terrain
        return Chunk(tiles, heights.tolist())

    def _render_chunk(self, chunk: Chunk):
        # Draws all of a chunk's tiles onto one image, so it's only done once
        surface: pygame.Surface = pygame.Surface((CHUNK_PX, CHUNK_PX)).convert()
        h_grid: list[list[int]] = chunk.get_heights()
        chunk.set_animated([])
        for y in range(CHUNK_SIZE):
            for x in range(CHUNK_SIZE):
                rect: pygame.Rect = pygame.Rect(x * BLOCK_SIZE, y * BLOCK_SIZE, BLOCK_SIZE, BLOCK_SIZE)
                hx, hy = x + 1, y + 1  # position in the bordered height grid
                h: int = h_grid[hy][hx]

                surface.blit(self._tileset.get(chunk.get_tiles()[y][x], h), rect)
                tile = chunk.get_tiles()[y][x]
                lowest = min(h_grid[hy - 1][hx], h_grid[hy + 1][hx], h_grid[hy][hx - 1], h_grid[hy][hx + 1])
                # Skip ledge tiles, so animation doesn't cover their edges
                if len(self._tileset.frames(tile)) > 1 and lowest >= h:
                    chunk.append_to_animated((rect.x, rect.y, tile, h))

                # Bottom edge (thicker for a bigger drop)
                drop: int = h - h_grid[hy + 1][hx]
                if drop > 0:
                    thickness: int = 12 if drop > 1 else 4
                    surface.fill(EDGE, (rect.x, rect.bottom - thickness, BLOCK_SIZE, thickness))
                # Thin edges above, left and right
                if h_grid[hy - 1][hx] < h:
                    surface.fill(EDGE, (rect.x, rect.y, BLOCK_SIZE, 2))
                if h_grid[hy][hx - 1] < h:
                    surface.fill(EDGE, (rect.x, rect.y, 2, BLOCK_SIZE))
                if h_grid[hy][hx + 1] < h:
                    surface.fill(EDGE, (rect.right - 2, rect.y, 2, BLOCK_SIZE))
        return surface

    def draw(self, screen: pygame.Surface, camera: Camera):
        # Draws only the chunks on screen
        columns, rows = self._chunk_range(screen.get_size(), camera)
        offset: pygame.Vector2 = camera.get_offset()
        ox: int = math.floor(offset.x)
        oy: int = math.floor(offset.y)

        for cy in rows:
            for cx in columns:
                chunk: Chunk = self._get_chunk(cx, cy)  # wrapped data...
                if chunk.get_surface() is None:
                    chunk.set_surface(self._render_chunk(chunk))
                # ...drawn at the unwrapped position, so seams are invisible
                screen.blit(chunk.get_surface(), (cx * CHUNK_PX - ox, cy * CHUNK_PX - oy))
                frame = pygame.time.get_ticks() // 250  # 4 frames per second
                left, top = cx * CHUNK_PX - ox, cy * CHUNK_PX - oy
                screen.blits([(self._tileset.get(t, h, frame), (left + x, top + y)) for x, y, t, h in chunk.get_animated()])

    def draw_debug(self, screen: pygame.Surface, camera: Camera):
        # Small map of the chunks around you, in the top-right corner
        cell: int = 16    # square size in pixels
        around: int = 3   # extra chunks shown on each side
        columns, rows = self._chunk_range(screen.get_size(), camera, margin=around)
        left: int = screen.get_width() - len(columns) * cell - 10
        top: int = 10
        now: int = pygame.time.get_ticks()

        for j, cy in enumerate(rows):
            for i, cx in enumerate(columns):
                chunk: Chunk | None = self._chunks.get(self._wrap_chunk(cx, cy))
                color: tuple[int, int, int]
                if chunk is None:
                    color = (60, 60, 60)        # gray: not loaded
                elif now - chunk.get_loaded_at() < 500:
                    color = (0, 220, 255)       # cyan: just loaded
                elif chunk.get_surface() is None:
                    color = (240, 200, 0)       # yellow: not drawn yet
                else:
                    color = (0, 170, 70)        # green: ready
                screen.fill(color, (left + i * cell, top + j * cell, cell - 1, cell - 1))

        # White box showing what your screen covers
        offset: pygame.Vector2 = camera.get_offset()
        w, h = screen.get_size()
        view: pygame.Rect = pygame.Rect(left + (offset.x / CHUNK_PX - columns.start) * cell, top + (offset.y / CHUNK_PX - rows.start) * cell,
                                        w / CHUNK_PX * cell, h / CHUNK_PX * cell)
        pygame.draw.rect(screen, "white", view, 2)

    def chunk_stats(self):
        # (chunks loaded, chunks drawn, approximate image memory in MB)
        drawn: int = sum(1 for chunk in self._chunks.values() if chunk.get_surface() is not None)
        memory_mb: float = drawn * CHUNK_PX * CHUNK_PX * 4 / 1_000_000
        return len(self._chunks), drawn, memory_mb