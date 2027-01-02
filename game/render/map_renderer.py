# Turns the Map's data into pictures. It reads the world but never changes it.

import math
import pygame
from game.core.settings import BLOCK_SIZE, CHUNK_SIZE, WORLD_HEIGHT
from game.core.camera import Camera
from game.world.map import Map, WATER_NAMES
from game.world.chunk import Chunk
from game.world.plants import PLANTS
from game.world.world_generator import ALL_TERRAINS
from game.render.tileset import TileSet
from typing import Callable
from game.config.game import GAME
from game.render.relief import brighten, slope_factor, depth_factor, draw_ledges, draw_pit
from game.render.sun import Sun, sun_at, FIXED

CHUNK_PX: int = CHUNK_SIZE * BLOCK_SIZE  # width of a chunk in pixels
BURNT_TINT: tuple[int, int, int] = (80, 65, 55)
FRAME_MS = 250  # time per animation frame

class ChunkImage:
    # Everything drawn for one chunk
    def __init__(self, chunk: Chunk, look: tuple, surface: pygame.Surface, animated: list, sprites: list, water: list, lights: list) -> None:
        self.chunk = chunk        # spots a chunk that was regenerated
        self.look = look          # snow and flooding it was drawn with
        self.surface = surface
        self.animated = animated  # (x, y, frames) of moving tiles
        self.sprites = sprites    # (x, foot y, frames) of plants
        self.water = water        # world tiles, for waves
        self.lights = lights      # (x, y, plant) that glow

class MapRenderer:
    def __init__(self, world_map: Map, tileset: TileSet | None = None, shade_level: int | None = None) -> None:
        self._map: Map = world_map
        self._tileset: TileSet = tileset or TileSet(ALL_TERRAINS, PLANTS[1:])
        self._shade_level: int | None = shade_level  # None = brighten by real height
        self._reach: int = self._tileset.largest_plant()  # how far off screen a plant can still show
        self._images: dict[tuple[int, int], ChunkImage] = {}

        # A see-through brown square, drawn over torn-up ground
        self._scar: pygame.Surface = pygame.Surface((BLOCK_SIZE, BLOCK_SIZE)).convert()
        self._scar.fill((95, 65, 40))
        self._scar.set_alpha(150)
        self._hour: float = 12.0
        self._season: float = 0.0

    def get_tileset(self) -> TileSet:
        return self._tileset

    def clear(self) -> None:
        # Frees the chunk pictures when another layer takes over
        self._images.clear()

    def set_time(self, hour: float, season: float) -> None:
        self._hour, self._season = hour, season

    def _sun(self, cy: int) -> Sun:
        if self._shade_level is not None:
            return FIXED  # no moving sun under water
        return sun_at(self._hour, self._season, (cy + 0.5) * CHUNK_SIZE / WORLD_HEIGHT)

    def lights(self, view_size: tuple[int, int], camera: Camera) -> list[tuple[tuple[int, int], int, tuple[int, int, int]]]:
        # (screen position, radius in pixels, color) for glowing things in or near view
        columns, rows = self._chunk_range(view_size, camera, margin=1)
        offset = camera.get_offset()
        ox, oy = math.floor(offset.x), math.floor(offset.y)
        found: list[tuple[tuple[int, int], int, tuple[int, int, int]]] = []
        for cy in rows:
            for cx in columns:
                image = self._images.get(self._map.wrap_chunk(cx, cy))
                if image is None:
                    continue
                for x, y, radius, color in image.lights:
                    found.append(((cx * CHUNK_PX - ox + x, cy * CHUNK_PX - oy + y), radius, color))
        return found

    def _chunk_range(self, view_size: tuple, camera: Camera, margin: int = 0) -> tuple[range, range]:
        # May run past the world edges, so the screen can show across a seam
        offset = camera.get_offset()
        ox, oy = math.floor(offset.x), math.floor(offset.y)
        columns = range(ox // CHUNK_PX - margin, (ox + view_size[0] - 1) // CHUNK_PX + 1 + margin)
        rows = range(oy // CHUNK_PX - margin, (oy + view_size[1] - 1) // CHUNK_PX + 1 + margin)
        return columns, rows

    # ---------- Keeping images up to date ----------

    def update(self, view_size: tuple, camera: Camera) -> None:
        # Keeps the chunks on screen plus one ring around them
        columns, rows = self._chunk_range(view_size, camera, margin=1)
        wanted = {self._map.wrap_chunk(cx, cy) for cy in rows for cx in columns}
        self._map.unload_except(wanted)
        for key in list(self._images):
            if key not in wanted:
                del self._images[key]

        # Only ONE slow job per frame: generate a chunk, or draw one
        for cy in rows:
            for cx in columns:
                chunk = self._map.peek_chunk(cx, cy)
                if chunk is None:
                    self._map.get_chunk(cx, cy)
                    return
                key = self._map.wrap_chunk(cx, cy)
                image = self._images.get(key)
                if (image is None or image.chunk is not chunk or chunk.get_redraw()
                        or image.look != self._look(*key)):
                    self._render_chunk(chunk)
                    return

    def _current(self, cx: int, cy: int, chunk: Chunk) -> ChunkImage:
        # The image for a chunk, redrawn or patched first if it can't wait
        key = self._map.wrap_chunk(cx, cy)
        image = self._images.get(key)
        if image is None or image.chunk is not chunk or chunk.get_redraw() == 2:
            return self._render_chunk(chunk)
        self._apply_burns(chunk, image)
        return image

    def _apply_burns(self, chunk: Chunk, image: ChunkImage) -> None:
        # Darkens single tiles, which keeps fires fast
        for x, y in chunk.take_burns():
            rect = pygame.Rect(x * BLOCK_SIZE, y * BLOCK_SIZE, BLOCK_SIZE, BLOCK_SIZE)
            image.surface.fill(BURNT_TINT, rect, special_flags=pygame.BLEND_RGB_MULT)
            spot = (rect.centerx, rect.bottom)  # remove the plant standing here
            image.sprites[:] = [s for s in image.sprites if (s[0], s[1]) != spot]

    def _look(self, cx: int, cy: int) -> tuple:
        # A short summary of a chunk's snow and flooding, to spot changes
        x, y, last = cx * CHUNK_SIZE, cy * CHUNK_SIZE, CHUNK_SIZE - 1
        points = ((x, y), (x + last, y), (x, y + last), (x + last, y + last), (x + 8, y + 8))
        return tuple(int(self._map.snow_at(*p) * 8) for p in points) + (self._map.get_flood_level(), self._sun(cy))

    # ---------- Drawing one chunk ----------

    def _choice(self, x: int, y: int) -> int:
        # A repeatable "random" number for a tile, used to pick its variant
        h = (x * 374761393 + y * 668265263) & 0xFFFFFFFF
        h = ((h ^ (h >> 13)) * 1274126177) & 0xFFFFFFFF
        return h >> 16

    def _render_chunk(self, chunk: Chunk) -> ChunkImage:
        # Draws a chunk once, and lists what must be redrawn each frame
        surface = pygame.Surface((CHUNK_PX, CHUNK_PX)).convert()
        animated: list = []
        sprites: list = []
        water: list = []
        lights: list = []
        x0, y0 = chunk.get_origin()
        tiles, heights = chunk.get_tiles(), chunk.get_heights()
        plants = chunk.get_plants()
        depths, slopes_x, slopes_y = chunk.get_depths(), chunk.get_slopes_x(), chunk.get_slopes_y()
        sun = self._sun(y0 // CHUNK_SIZE)

        for y in range(CHUNK_SIZE):
            for x in range(CHUNK_SIZE):
                rect = pygame.Rect(x * BLOCK_SIZE, y * BLOCK_SIZE, BLOCK_SIZE, BLOCK_SIZE)
                hx, hy = x + 1, y + 1  # position in the bordered height grid
                wx, wy = x0 + x, y0 + y
                choice = self._choice(wx, wy)
                name = tiles[y][x].get_name()

                # Plants are sprites, so they can be in front of or behind you
                if plants[y][x]:
                    plant = PLANTS[plants[y][x]]
                    sprites.append((rect.centerx, rect.bottom, self._tileset.plant(plant.get_name(), choice), plant.is_ground_art()))
                    if plant.get_light():
                        lights.append((rect.centerx, rect.centery, int(plant.get_light_tiles() * BLOCK_SIZE), plant.get_light()))

                shade = heights[hy][hx] if self._shade_level is None else self._shade_level
                glow = tiles[y][x].get_glow()
                if glow and wx % 3 == 0 and wy % 3 == 0:  # a few lights cover a whole pool
                    lights.append((rect.centerx, rect.centery, int(GAME.light.lava_tiles * BLOCK_SIZE), glow))
                if tiles[y][x].is_flat():  # walls, water and lava: no lighting or ledges
                    variant = choice if tiles[y][x].is_varied() else 0
                    frames = [art.copy() for art in self._tileset.tile(name, variant, shade)]
                    if tiles[y][x].is_chasm():
                        for frame in frames:
                            draw_pit(frame, heights, hx, hy, choice)
                else:
                    # Open water is colored by depth, dry ground is lit by its slope
                    wet = name in WATER_NAMES
                    slope_x, slope_y = slopes_x[y][x], slopes_y[y][x]
                    light = depth_factor(depths[y][x]) if wet else slope_factor(slope_x, slope_y, sun)
                    rocky = not wet and math.hypot(slope_x, slope_y) >= GAME.relief.steep_meters
                    frames = []
                    for art in self._tileset.tile(name, choice, shade):
                        frame = art.copy()  # copy, so the shared art isn't changed
                        brighten(frame, light)
                        draw_ledges(frame, heights, hx, hy, choice, rocky, sun)
                        frames.append(frame)

                if self._map.is_scarred(wx, wy):
                    for frame in frames:
                        frame.blit(self._scar, (0, 0))
                if self._map.is_burnt(wx, wy):
                    for frame in frames:
                        frame.fill(BURNT_TINT, special_flags=pygame.BLEND_RGB_MULT)
                if name in WATER_NAMES:
                    water.append((wx, wy))
                elif self._map.is_flooded(wx, wy):
                    for frame in frames:
                        frame.fill((150, 185, 245), special_flags=pygame.BLEND_RGB_MULT)
                snow = self._map.snow_at(wx, wy)
                dry = name not in WATER_NAMES and name != "lava"
                if dry and choice % 100 < snow * 100:  # deeper snow covers more tiles
                    glow = int(45 + 90 * snow)
                    for frame in frames:
                        frame.fill((glow, glow, glow + 8), special_flags=pygame.BLEND_RGB_ADD)

                surface.blit(frames[0], rect)
                if len(frames) > 1:
                    animated.append((rect.x, rect.y, frames))

        key = (x0 // CHUNK_SIZE, y0 // CHUNK_SIZE)
        image = ChunkImage(chunk, self._look(*key), surface, animated, sprites, water, lights)
        self._images[key] = image
        chunk.clear_changes()
        return image

    # ---------- Drawing to the screen ----------

    def draw(self, screen: pygame.Surface, camera: Camera) -> None:
        columns, rows = self._chunk_range(screen.get_size(), camera)
        offset = camera.get_offset()
        ox, oy = math.floor(offset.x), math.floor(offset.y)
        frame = pygame.time.get_ticks() // FRAME_MS

        for cy in rows:
            for cx in columns:
                image = self._current(cx, cy, self._map.get_chunk(cx, cy))
                left, top = cx * CHUNK_PX - ox, cy * CHUNK_PX - oy
                screen.blit(image.surface, (left, top))
                screen.blits([(frames[frame % len(frames)], (left + x, top + y))
                              for x, y, frames in image.animated], doreturn=False)

    def tall_plants(self, view_size: tuple[int, int], camera: Camera, shake: Callable[[int, int], int]) -> list:
        # (foot y, image, screen rect) for plants, top first
        columns, rows = self._chunk_range(view_size, camera, margin=1)
        offset = camera.get_offset()
        ox, oy = math.floor(offset.x), math.floor(offset.y)
        frame = pygame.time.get_ticks() // FRAME_MS
        screen = pygame.Rect((0, 0), view_size)
        reach = self._reach
        right, bottom = view_size[0] + reach, view_size[1] + reach
        found: list = []
        for cy in rows:
            for cx in columns:
                chunk = self._map.peek_chunk(cx, cy)
                key = self._map.wrap_chunk(cx, cy)
                image = self._images.get(key)
                if chunk is None or image is None:
                    continue
                self._apply_burns(chunk, image)
                left, top = cx * CHUNK_PX - ox, cy * CHUNK_PX - oy
                if left > right or top > bottom or left + CHUNK_PX < -reach or top + CHUNK_PX < -reach:
                    continue  # the whole chunk is off screen
                for x, foot, frames, flat in image.sprites:
                    sx, sy = left + x, top + foot
                    if not (-reach < sx < right and 0 < sy < bottom):
                        continue  # cheap test before any slower work
                    tile_x = key[0] * CHUNK_SIZE + x // BLOCK_SIZE
                    tile_y = key[1] * CHUNK_SIZE + (foot - 1) // BLOCK_SIZE
                    picture = frames[frame % len(frames)]
                    rect = picture.get_rect(midbottom=(sx + shake(tile_x, tile_y), sy))
                    if rect.colliderect(screen):
                        found.append((sy, picture, rect))
        return sorted(found, key=lambda item: item[0])

    def draw_waves(self, screen: pygame.Surface, camera: Camera, strength: float) -> None:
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
                image = self._images.get(self._map.wrap_chunk(cx, cy))
                if image is None:
                    continue
                for wx, wy in image.water:
                    swell = math.sin(now + wx * 0.7 + wy * 1.9)
                    if swell < 0.97 - 0.5 * strength:
                        continue
                    x = (cx * CHUNK_SIZE + wx % CHUNK_SIZE) * BLOCK_SIZE - ox
                    y = (cy * CHUNK_SIZE + wy % CHUNK_SIZE) * BLOCK_SIZE - oy
                    crest = y + 16 - swell * 6 * strength
                    pygame.draw.lines(screen, (220, 240, 255), False,
                                      [(x + 4, crest + 4), (x + 4 + width / 2, crest), (x + 4 + width, crest + 4)], 2)

    # ---------- Debug ----------

    def draw_debug(self, screen: pygame.Surface, camera: Camera) -> None:
        # Small map of the chunks around you, below the minimap
        cell, around = 16, 3
        columns, rows = self._chunk_range(screen.get_size(), camera, margin=around)
        left = screen.get_width() - len(columns) * cell - 10
        top = 240
        now = pygame.time.get_ticks()

        for j, cy in enumerate(rows):
            for i, cx in enumerate(columns):
                chunk = self._map.peek_chunk(cx, cy)
                if chunk is None:
                    color = (60, 60, 60)        # gray: not loaded
                elif now - chunk.get_loaded_at() < 500:
                    color = (0, 220, 255)       # cyan: just loaded
                elif self._map.wrap_chunk(cx, cy) not in self._images:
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

    def chunk_stats(self) -> tuple[int, int, float]:
        # (chunks loaded, chunks drawn, approximate image memory in MB)
        drawn = len(self._images)
        memory_mb = drawn * CHUNK_PX * CHUNK_PX * 4 / 1_000_000
        return len(self._map.loaded_chunks()), drawn, memory_mb