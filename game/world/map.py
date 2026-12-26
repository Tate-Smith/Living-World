import math
import random
import numpy as np
import pygame
from game.core.settings import BLOCK_SIZE, CHUNK_SIZE
from game.world.terrain import Terrain
from game.core.camera import Camera
from game.world.chunk import Chunk
from game.world.world_generator import generate, ALL_TERRAINS as TERRAINS
from game.render.tileset import TileSet
from game.world.plants import PLANTS

WATER_NAMES = ("water", "deep water", "lake", "river")
SCAR_HEALS, BURN_HEALS, PLANT_REGROWS = 120, 180, 300
FUEL_GROUND = ("grass", "savanna", "forest floor", "taiga", "rainforest floor")
CHUNK_PX: int = CHUNK_SIZE * BLOCK_SIZE  # width of a chunk in pixels
EDGE: tuple[int, int, int] = (40, 30, 20)  # color of ledge edges
FRAME_MS = 250  # time per animation frame

class Map:
    def __init__(self, width: int, height: int, seed: int):
        self._width = width    # in tiles, a multiple of CHUNK_SIZE
        self._height = height
        self._seed = seed
        self._chunks: dict[tuple[int, int], Chunk] = {}    # loaded chunks only
        self._edits: dict[tuple[int, int], Terrain] = {}   # changes made in play
        self._tileset = TileSet(TERRAINS, PLANTS[1:])
        self._burnt: dict = {}      # charred tile -> age in seconds
        self._cleared: dict = {}    # tile -> [plant id it had, age]
        self._scars: dict = {}      # torn-up tile -> age
        self._snow_patches: list = []  # (x, y, radius, depth) of lying snow
        self._flood_level = 0       # 0 to 3, how far water has spread
        self._looks: dict = {}      # chunk -> (snow, flood) it was drawn with
        self._water_spots: dict = {}  # chunk -> water tiles, for waves
        self._flooded: dict = {}    # chunk -> flooded tiles
        self._scar = pygame.Surface((BLOCK_SIZE, BLOCK_SIZE)).convert()
        self._scar.fill((95, 65, 40))
        self._scar.set_alpha(150)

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

    def get_plant(self, x: int, y: int):
        x, y = x % self._width, y % self._height
        chunk = self._get_chunk(x // CHUNK_SIZE, y // CHUNK_SIZE)
        return PLANTS[chunk.get_plants()[y % CHUNK_SIZE][x % CHUNK_SIZE]]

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

    def _chunk_range(self, view_size: tuple, camera: Camera, margin: int = 0):
        # May run past the world edges, so the screen can show across a seam
        offset = camera.get_offset()
        ox, oy = math.floor(offset.x), math.floor(offset.y)
        columns = range(ox // CHUNK_PX - margin, (ox + view_size[0] - 1) // CHUNK_PX + 1 + margin)
        rows = range(oy // CHUNK_PX - margin, (oy + view_size[1] - 1) // CHUNK_PX + 1 + margin)
        return columns, rows

    def update(self, view_size: tuple, camera: Camera):
        # Keeps the chunks on screen plus one ring around them
        columns, rows = self._chunk_range(view_size, camera, margin=1)
        wanted = {self._wrap_chunk(cx, cy) for cy in rows for cx in columns}

        for key in list(self._chunks):  # list() lets us delete while looping
            if key not in wanted:
                del self._chunks[key]

        # Only ONE slow job per frame: generate a chunk, or draw one
        for cy in rows:
            for cx in columns:
                chunk = self._chunks.get(self._wrap_chunk(cx, cy))
                if chunk is None:
                    self._get_chunk(cx, cy)
                    return
                look = self._look(*self._wrap_chunk(cx, cy))
                if (chunk.get_surface() is None or self._looks.get(self._wrap_chunk(cx, cy)) != look):
                    self._render_chunk(chunk)
                    return

    def _generate_chunk(self, cx: int, cy: int):
        x0, y0 = cx * CHUNK_SIZE, cy * CHUNK_SIZE  # top-left tile of the chunk

        # Every tile in the chunk, plus one extra on each side for ledge edges
        xs, ys = np.meshgrid(np.arange(x0 - 1, x0 + CHUNK_SIZE + 1),
                             np.arange(y0 - 1, y0 + CHUNK_SIZE + 1))
        ids, heights, plants = generate(xs, ys, self._width, self._height, self._seed)

        # Trim the border, then turn ids into Terrain objects
        tiles = [[TERRAINS[i] for i in row] for row in ids[1:-1, 1:-1].tolist()]

        # Re-apply any changes made to this chunk earlier
        for (x, y), terrain in self._edits.items():
            if x0 <= x < x0 + CHUNK_SIZE and y0 <= y < y0 + CHUNK_SIZE:
                tiles[y - y0][x - x0] = terrain
        # Keep storm damage after a chunk is unloaded and made again
        for y in range(CHUNK_SIZE):
            for x in range(CHUNK_SIZE):
                if (x0 + x, y0 + y) in self._cleared:
                    plants[y + 1, x + 1] = 0
        return Chunk(x0, y0, tiles, heights.tolist(), plants[1:-1, 1:-1].tolist())

    def _choice(self, x: int, y: int):
        # A repeatable "random" number for a tile, used to pick its variant
        h = (x * 374761393 + y * 668265263) & 0xFFFFFFFF
        h = ((h ^ (h >> 13)) * 1274126177) & 0xFFFFFFFF
        return h >> 16

    def _draw_edges(self, surface: pygame.Surface, rect: pygame.Rect, grid: list,
                    hx: int, hy: int):
        # Dark lines where the neighbor is lower
        h = grid[hy][hx]
        drop = h - grid[hy + 1][hx]
        if drop > 0:  # bottom edge, thicker for a bigger drop
            thickness = 12 if drop > 1 else 4
            surface.fill(EDGE, (rect.x, rect.bottom - thickness, BLOCK_SIZE, thickness))
        if grid[hy - 1][hx] < h:
            surface.fill(EDGE, (rect.x, rect.y, BLOCK_SIZE, 2))
        if grid[hy][hx - 1] < h:
            surface.fill(EDGE, (rect.x, rect.y, 2, BLOCK_SIZE))
        if grid[hy][hx + 1] < h:
            surface.fill(EDGE, (rect.right - 2, rect.y, 2, BLOCK_SIZE))

    def _render_chunk(self, chunk: Chunk):
        # Draws a chunk's image once, and lists what must be redrawn each frame
        surface = pygame.Surface((CHUNK_PX, CHUNK_PX)).convert()
        animated, sprites = [], []
        water, flooded = [], set()
        x0, y0 = chunk.get_origin()
        tiles, heights = chunk.get_tiles(), chunk.get_heights()
        plants = chunk.get_plants()

        for y in range(CHUNK_SIZE):
            for x in range(CHUNK_SIZE):
                rect = pygame.Rect(x * BLOCK_SIZE, y * BLOCK_SIZE, BLOCK_SIZE, BLOCK_SIZE)
                hx, hy = x + 1, y + 1  # position in the bordered height grid
                choice = self._choice(x0 + x, y0 + y)
                name = tiles[y][x].get_name()

                if plants[y][x]:
                    plant = PLANTS[plants[y][x]]
                    images = self._tileset.plant(plant.get_name(), choice)
                    sprites.append((rect.centerx, rect.bottom, images))

                frames = []
                for image in self._tileset.tile(name, choice, heights[hy][hx]):
                    frame = image.copy()
                    self._draw_edges(frame, frame.get_rect(), heights, hx, hy)
                    frames.append(frame)

                # Everything that changes a tile's look goes BEFORE it's drawn
                if (x0 + x, y0 + y) in self._scars:
                    for frame in frames:
                        frame.blit(self._scar, (0, 0))
                if (x0 + x, y0 + y) in self._burnt:
                    for frame in frames:
                        frame.fill((80, 65, 55), special_flags=pygame.BLEND_RGB_MULT)
                if name in WATER_NAMES:
                    water.append((x0 + x, y0 + y))
                elif self._floods(x0 + x, y0 + y, heights[hy][hx]):
                    flooded.add((x0 + x, y0 + y))
                    for frame in frames:
                        frame.fill((150, 185, 245), special_flags=pygame.BLEND_RGB_MULT)
                snow = self._snow_at(x0 + x, y0 + y)
                dry = name not in WATER_NAMES and name != "lava"
                if dry and choice % 100 < snow * 100:
                    glow = int(45 + 90 * snow)
                    for frame in frames:
                        frame.fill((glow, glow, glow + 8), special_flags=pygame.BLEND_RGB_ADD)

                surface.blit(frames[0], rect)
                if len(frames) > 1:
                    animated.append((rect.x, rect.y, frames))

        chunk.set_image(surface, animated, sprites)
        key = (x0 // CHUNK_SIZE, y0 // CHUNK_SIZE)
        self._looks[key] = self._look(*key)
        self._water_spots[key] = water
        self._flooded[key] = flooded

    def draw(self, screen: pygame.Surface, camera: Camera):
        # Draws only the chunks on screen
        columns, rows = self._chunk_range(screen.get_size(), camera)
        offset = camera.get_offset()
        ox, oy = math.floor(offset.x), math.floor(offset.y)
        frame = pygame.time.get_ticks() // FRAME_MS

        for cy in rows:
            for cx in columns:
                chunk = self._get_chunk(cx, cy)
                if chunk.get_surface() is None:  # not prepared yet, so do it now
                    self._render_chunk(chunk)
                left, top = cx * CHUNK_PX - ox, cy * CHUNK_PX - oy
                screen.blit(chunk.get_surface(), (left, top))
                screen.blits([(images[frame % len(images)], (left + x, top + y)) for x, y, images in chunk.get_animated()], doreturn=False)

    def damage(self, x: float, y: float, radius: int, level: int):
        # Tears up plants and ground in a circle
        changed = set()
        for tx in range(int(x) - radius, int(x) + radius + 1):
            for ty in range(int(y) - radius, int(y) + radius + 1):
                if (tx - x) ** 2 + (ty - y) ** 2 > radius ** 2:
                    continue
                wx, wy = tx % self._width, ty % self._height
                chunk = self._chunks.get((wx // CHUNK_SIZE, wy // CHUNK_SIZE))
                if chunk is None:
                    continue  # only loaded land can be damaged
                lx, ly = wx % CHUNK_SIZE, wy % CHUNK_SIZE

                plant = PLANTS[chunk.get_plants()[ly][lx]]
                if plant:  # trees need a stronger storm than grass
                    chance = 0.25 * (level - 1) if plant.is_solid() else 0.25 * level
                    if random.random() < chance:
                        self._cleared[wx, wy] = [chunk.get_plants()[ly][lx], 0.0]
                        chunk.get_plants()[ly][lx] = 0
                        changed.add(chunk)

                wet = chunk.get_tiles()[ly][lx].get_name() in ("water", "deep water", "lake", "river", "lava")
                if (not wet and (wx, wy) not in self._scars and random.random() < 0.15 * (level - 1)):
                    self._scars[wx, wy] = 0.0
                    changed.add(chunk)
        for chunk in changed:
            if chunk.get_surface() is not None:
                self._render_chunk(chunk)

    def tall_plants(self, view_size: tuple, camera: Camera):
        # (foot y, image, screen rect) for big or moving plants, top first
        columns, rows = self._chunk_range(view_size, camera, margin=1)
        offset = camera.get_offset()
        ox, oy = math.floor(offset.x), math.floor(offset.y)
        frame = pygame.time.get_ticks() // FRAME_MS
        screen = pygame.Rect((0, 0), view_size)
        found = []
        for cy in rows:
            for cx in columns:
                # .get() never generates a chunk here
                chunk = self._chunks.get(self._wrap_chunk(cx, cy))
                if chunk is None:
                    continue
                for x, foot, images in chunk.get_sprites():
                    place = (cx * CHUNK_PX - ox + x, cy * CHUNK_PX - oy + foot)
                    image = images[frame % len(images)]
                    rect = image.get_rect(midbottom=place)
                    if rect.colliderect(screen):
                        found.append((place[1], image, rect))
        return sorted(found, key=lambda item: item[0])

    def draw_debug(self, screen: pygame.Surface, camera: Camera):
        # Small map of the chunks around you, below the minimap
        cell, around = 16, 3  # square size in pixels, extra chunks on each side
        columns, rows = self._chunk_range(screen.get_size(), camera, margin=around)
        left = screen.get_width() - len(columns) * cell - 10
        top = 240
        now = pygame.time.get_ticks()

        for j, cy in enumerate(rows):
            for i, cx in enumerate(columns):
                chunk = self._chunks.get(self._wrap_chunk(cx, cy))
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
        offset = camera.get_offset()
        w, h = screen.get_size()
        view = pygame.Rect(left + (offset.x / CHUNK_PX - columns.start) * cell, top + (offset.y / CHUNK_PX - rows.start) * cell,
                           w / CHUNK_PX * cell, h / CHUNK_PX * cell)
        pygame.draw.rect(screen, "white", view, 2)

    def chunk_stats(self):
        # (chunks loaded, chunks drawn, approximate image memory in MB)
        drawn = sum(1 for chunk in self._chunks.values() if chunk.get_surface() is not None)
        memory_mb = drawn * CHUNK_PX * CHUNK_PX * 4 / 1_000_000
        return len(self._chunks), drawn, memory_mb

    def get_fuel(self, x: int, y: int):
        # 1 = a plant to burn, 0.5 = bare grassy ground, 0 = can't burn
        wx, wy = x % self._width, y % self._height
        chunk = self._chunks.get((wx // CHUNK_SIZE, wy // CHUNK_SIZE))
        if chunk is None or (wx, wy) in self._burnt:
            return 0.0  # fire only spreads through loaded land
        lx, ly = wx % CHUNK_SIZE, wy % CHUNK_SIZE
        ground = chunk.get_tiles()[ly][lx].get_name()
        if chunk.get_plants()[ly][lx] and ground not in ("water", "lake", "river"):
            return 1.0
        return 0.5 if ground in FUEL_GROUND else 0.0

    def burn(self, x: int, y: int):
        # Chars one tile. Only that tile is redrawn, which keeps fires fast.
        wx, wy = x % self._width, y % self._height
        chunk = self._chunks.get((wx // CHUNK_SIZE, wy // CHUNK_SIZE))
        if chunk is None:
            return
        lx, ly = wx % CHUNK_SIZE, wy % CHUNK_SIZE
        self._burnt[wx, wy] = 0.0
        if chunk.get_plants()[ly][lx]:
            self._cleared[wx, wy] = [chunk.get_plants()[ly][lx], 0.0]
        chunk.get_plants()[ly][lx] = 0
        surface = chunk.get_surface()
        if surface is None:
            return
        rect = pygame.Rect(lx * BLOCK_SIZE, ly * BLOCK_SIZE, BLOCK_SIZE, BLOCK_SIZE)
        surface.fill((80, 65, 55), rect, special_flags=pygame.BLEND_RGB_MULT)
        spot = (rect.centerx, rect.bottom)
        chunk.get_sprites()[:] = [s for s in chunk.get_sprites() if (s[0], s[1]) != spot]

    def _floods(self, x: int, y: int, height: int):
        # Flat ground near a river or lake goes under in heavy rain
        reach = self._flood_level
        for dx in range(-reach, reach + 1):
            for dy in range(-reach, reach + 1):
                wx, wy = (x + dx) % self._width, (y + dy) % self._height
                chunk = self._chunks.get((wx // CHUNK_SIZE, wy // CHUNK_SIZE))
                if chunk is None:
                    continue
                lx, ly = wx % CHUNK_SIZE, wy % CHUNK_SIZE
                if (chunk.get_tiles()[ly][lx].get_name() in ("river", "lake")
                        and chunk.get_heights()[ly + 1][lx + 1] == height):
                    return True
        return False

    def is_flooded(self, x: int, y: int):
        x, y = x % self._width, y % self._height
        return (x, y) in self._flooded.get((x // CHUNK_SIZE, y // CHUNK_SIZE), ())

    def set_look(self, snow_patches: list, flood: int):
        # Chunks redraw one per frame when their snow or flooding changes
        self._snow_patches, self._flood_level = snow_patches, flood

    def _snow_at(self, x: int, y: int):
        # Snow depth on one tile, 0 to 1
        best = 0.0
        for px, py, radius, depth in self._snow_patches:
            dx = (x - px + self._width / 2) % self._width - self._width / 2
            dy = (y - py + self._height / 2) % self._height - self._height / 2
            edge = 1 - math.hypot(dx, dy) / radius
            best = max(best, depth * min(1.0, edge * 4))
        return best

    def _look(self, cx: int, cy: int):
        # A short summary of a chunk's snow and flooding, to spot changes
        x, y, last = cx * CHUNK_SIZE, cy * CHUNK_SIZE, CHUNK_SIZE - 1
        points = ((x, y), (x + last, y), (x, y + last), (x + last, y + last), (x + 8, y + 8))
        return tuple(int(self._snow_at(*p) * 8) for p in points) + (self._flood_level,)

    def heal(self, seconds: float):
        # Ages the damage, and brings plants back when enough time has passed
        redraw = set()
        for marks, limit in ((self._scars, SCAR_HEALS), (self._burnt, BURN_HEALS)):
            for spot in list(marks):
                marks[spot] += seconds
                if marks[spot] >= limit:
                    del marks[spot]
                    redraw.add(spot)
        for spot, entry in list(self._cleared.items()):
            entry[1] += seconds
            if entry[1] < PLANT_REGROWS or spot in self._burnt:
                continue
            del self._cleared[spot]
            chunk = self._chunks.get((spot[0] // CHUNK_SIZE, spot[1] // CHUNK_SIZE))
            if chunk is not None:
                chunk.get_plants()[spot[1] % CHUNK_SIZE][spot[0] % CHUNK_SIZE] = entry[0]
                redraw.add(spot)
        for x, y in redraw:  # forget how those chunks look, so they're redrawn
            self._looks.pop((x // CHUNK_SIZE, y // CHUNK_SIZE), None)

    def draw_waves(self, screen: pygame.Surface, camera: Camera, strength: float):
        # Whitecaps on visible water. Stronger wind = more and bigger ones.
        if strength < 0.1:
            return
        columns, rows = self._chunk_range(screen.get_size(), camera)
        offset = camera.get_offset()
        ox, oy = math.floor(offset.x), math.floor(offset.y)
        now = pygame.time.get_ticks() / 400
        width = 8 + int(18 * strength)
        for cy in rows:
            for cx in columns:
                key = self._wrap_chunk(cx, cy)
                for wx, wy in self._water_spots.get(key, ()):
                    swell = math.sin(now + wx * 0.7 + wy * 1.9)
                    if swell < 0.97 - 0.5 * strength:
                        continue
                    x = (cx * CHUNK_SIZE + wx % CHUNK_SIZE) * BLOCK_SIZE - ox
                    y = (cy * CHUNK_SIZE + wy % CHUNK_SIZE) * BLOCK_SIZE - oy
                    crest = y + 16 - swell * 6 * strength
                    pygame.draw.lines(screen, (220, 240, 255), False,
                                      [(x + 4, crest + 4), (x + 4 + width / 2, crest),
                                       (x + 4 + width, crest + 4)], 2)