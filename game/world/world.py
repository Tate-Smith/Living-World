# World is the "front door" to the map. Other systems ask World,
# and World asks Map, so they never need to know about chunks.

import random
import pygame
from game.core.settings import BLOCK_SIZE, CHUNK_SIZE, WORLD_WIDTH, WORLD_HEIGHT, SPAWN_RADIUS
from game.world.map import Map, WATER_NAMES
from game.content.terrain import Terrain, GRASS
from game.core.camera import Camera
from game.world.geology import geology_at
import numpy as np
from game.world.elevation import elevation
from game.world.climate import temperature
from game.world.rainfall import rainfall
from game.world.hydrology import water_map
from game.world.world_generator import biome_info
from game.world.overview import overview
from game.world.growth import RegionalGrowth
from game.render.map_renderer import MapRenderer
from typing import Callable
from game.world.placed import PlacedObjects
from game.config.game import GAME
from game.world.water import WaterInfo
from game.world.layers import SURFACE, UNDERWATER, CAVES
from game.world.cave_generator import entrances_near, layout, depth_field, POOL_WATER, POOL_LAVA
from game.world.seabed import generate_underwater
from game.content.caves import FLOOR_FOR_WALL
from game.world.sites import Site, sites_near, generate_surface_sites, generate_cave_sites

class World:
    def __init__(self, seed=42):
        self._seed = seed  # remembered so other methods can use it
        # One Map per layer. A layer's chunks only exist while you're on it.
        self._surface: Map = Map(WORLD_WIDTH, WORLD_HEIGHT, seed, generate_surface_sites)
        self._under: Map = Map(WORLD_WIDTH, WORLD_HEIGHT, seed, generate_underwater)
        self._caves: Map = Map(WORLD_WIDTH, WORLD_HEIGHT, seed, generate_cave_sites)
        self._maps: dict[str, Map] = {SURFACE: self._surface, UNDERWATER: self._under, CAVES: self._caves}
        self._placed: PlacedObjects = PlacedObjects()
        surface_view = MapRenderer(self._surface)
        # 25 is the height that leaves tile art at normal brightness
        under_view = MapRenderer(self._under, surface_view.get_tileset(), shade_level=25)
        cave_view = MapRenderer(self._caves, surface_view.get_tileset(), shade_level=25)
        self._renderers: dict[str, MapRenderer] = {SURFACE: surface_view, UNDERWATER: under_view, CAVES: cave_view}
        self._layer: str = SURFACE
        self._map: Map = self._surface            # the layer you're on
        self._renderer: MapRenderer = surface_view
        self._growth: RegionalGrowth = RegionalGrowth(WORLD_WIDTH, WORLD_HEIGHT, seed)
        water_map(WORLD_WIDTH, WORLD_HEIGHT, seed)  # do the slow water step at startup

    def get_layer(self) -> str:
        return self._layer

    def set_layer(self, layer: str) -> None:
        if layer == self._layer:
            return
        self._renderer.clear()
        self._map.unload_except(set())  # changes are kept, only chunks are freed
        self._layer = layer
        self._map = self._maps[layer]
        self._placed.set_layer(layer)
        self._renderer = self._renderers[layer]

    def get_surface_water(self, x: int, y: int) -> WaterInfo | None:
        return self._surface.get_water(x, y)

    def set_time(self, hour: float, season: float) -> None:
        # Moves the sun, which redraws shadows a chunk at a time
        self._renderers[SURFACE].set_time(hour, season)

    def visible_lights(self, view_size: tuple[int, int], camera: Camera) -> list:
        return self._renderer.lights(view_size, camera)

    def get_depth(self, x: int, y: int) -> float:
        return self._map.get_depth(x, y)
        
    def overview(self):
        return overview(WORLD_WIDTH, WORLD_HEIGHT, self._seed, 1024)

    def get_placed(self) -> PlacedObjects:
        return self._placed

    def size_px(self):
        # Returns the size of the world in pixels
        return pygame.Vector2(WORLD_WIDTH * BLOCK_SIZE, WORLD_HEIGHT * BLOCK_SIZE)

    def find_spawn(self, grassland_only: bool = False) -> pygame.Vector2:
        # Picks random tiles until one is dry, open land in any biome.
        # Seeded, so the same world always gives the same spawn point.
        # grassland_only keeps the respawn point of worlds made before this.
        rng = random.Random(self._seed)
        ocean = water_map(WORLD_WIDTH, WORLD_HEIGHT, self._seed)["ocean"]
        rows, columns = ocean.shape
        wet = WATER_NAMES + ("lava", "ice")
        for _ in range(10000):
            x, y = rng.randrange(WORLD_WIDTH), rng.randrange(WORLD_HEIGHT)
            # Skipping open sea first avoids building chunks for nothing
            if not grassland_only and ocean[y * rows // WORLD_HEIGHT, x * columns // WORLD_WIDTH]:
                continue
            # Check the tile and four tiles 8 away, to avoid tiny sandbars
            spots = [(x, y), (x - 8, y), (x + 8, y), (x, y - 8), (x, y + 8)]
            tiles = [self._map.get_tile(tx, ty) for tx, ty in spots]
            if grassland_only:
                suitable = all(t is GRASS for t in tiles)
            else:
                suitable = all(t.get_name() not in wet for t in tiles)
            pos = pygame.Vector2(x + 0.5, y + 0.5) * BLOCK_SIZE
            if suitable and not self.collides(pos, r=16):
                return pos  # tile center
        # Practically never happens, but don't crash over it
        return pygame.Vector2(WORLD_WIDTH, WORLD_HEIGHT) * BLOCK_SIZE / 2

    def can_move(self, old_pos : pygame.Vector2, new_pos : pygame.Vector2, r : int):
        # A tree can regrow on top of you, so always let you walk out of one
        if self.collides(new_pos, r) and not self.collides(old_pos, r):
            return False

        if self._layer == UNDERWATER:  # you swim over ledges
            return not self.collides(new_pos, r) or self.collides(old_pos, r)  # you swim over ledges

        climb : int = self._ground_height(new_pos, r) - self._ground_height(old_pos, r)
        return climb <= GAME.player.max_climb_levels  # taller steps are cliffs

    def _ground_height(self, pos : pygame.Vector2, r : int):
        # The highest tile under any part of the player
        xs : range = range(int(pos.x - r) // BLOCK_SIZE, int(pos.x + r - 1) // BLOCK_SIZE + 1)
        ys : range = range(int(pos.y - r) // BLOCK_SIZE, int(pos.y + r - 1) // BLOCK_SIZE + 1)
        return max(self._map.get_height(x, y) for y in ys for x in xs)

    def get_elevation(self, x: int, y: int) -> tuple[float, float]:
        # (meters above sea level, rise from the tile up and to the left)
        return self._map.get_elevation(x, y)

    def get_water(self, x: int, y: int) -> WaterInfo | None:
        return self._map.get_water(x, y)

    def speed_at(self, pos: pygame.Vector2) -> float:
        if self._layer == UNDERWATER:
            return GAME.underwater.swim_speed
        # Movement multiplier from terrain, water depth and flooding
        x, y = int(pos.x) // BLOCK_SIZE, int(pos.y) // BLOCK_SIZE
        water = self._map.get_water(x, y)
        if water and not water.frozen:
            return GAME.water.swim_speed if water.is_deep() else GAME.water.wade_speed
        speed = self._map.get_tile(x, y).get_speed()
        if self._map.is_flooded(x, y):
            return speed * GAME.water.flood_speed
        return speed

    def collides(self, pos : pygame.Vector2, r : int = 10):
        # True if a circle of radius r at pos touches solid terrain or a tree
        xs : range = range(int(pos.x - r) // BLOCK_SIZE, int(pos.x + r - 1) // BLOCK_SIZE + 1)
        ys : range = range(int(pos.y - r) // BLOCK_SIZE, int(pos.y + r - 1) // BLOCK_SIZE + 1)

        if self._placed.blocks(xs, ys):
            return True

        tiles = (self._map.get_tile(x, y) for y in ys for x in xs)
        if any(t is None or t.get_solid() for t in tiles):
            return True
        plants = (self._map.get_plant(x, y) for y in ys for x in xs)
        return any(p is not None and p.is_solid() for p in plants)

    def draw(self, screen: pygame.Surface, camera: Camera) -> None:
        self._renderer.draw(screen, camera)

    def update(self, view_size: tuple, camera: Camera) -> None:
        # Loads and unloads chunks as the camera moves
        self._renderer.update(view_size, camera)

    def draw_waves(self, screen: pygame.Surface, camera: Camera, strength: float) -> None:
        self._renderer.draw_waves(screen, camera, strength)

    def draw_tall(self, screen: pygame.Surface, camera: Camera, feet: float, draw_player, animals: list, shake: Callable[[int, int], int]) -> None:
        plants = self._renderer.tall_plants(screen.get_size(), camera, shake)
        # Animals are sorted in with the plants, so trees can hide them
        plants = sorted(plants + animals, key=lambda item: item[0])

        # Ground cover (one tile or shorter) always goes underneath the player
        for foot, image, rect in plants:
            if rect.height <= BLOCK_SIZE or foot == float("-inf"):
                screen.blit(image, rect)

        # Taller plants are in front only if their base is below your feet
        drawn = False
        for foot, image, rect in plants:
            if rect.height > BLOCK_SIZE and foot != float("-inf"):
                if not drawn and foot > feet:
                    draw_player(screen, camera)
                    drawn = True
                screen.blit(image, rect)
        if not drawn:
            draw_player(screen, camera)

    # ---------- Things other systems do to the world ----------

    def damage(self, hits: list):
        # hits are (x, y, radius, strength) from the weather
        for hit in hits:
            self._surface.damage(*hit)

    def get_hits(self, x: int, y: int) -> int:
        return self._map.get_hits(x, y)

    def hit_plant(self, x: int, y: int) -> int:
        return self._map.hit_plant(x, y)

    def get_fuel(self, x: int, y: int):
        return self._surface.get_fuel(x, y)

    def burn(self, x: int, y: int):
        self._surface.burn(x, y)

    def get_biome(self, x: int, y: int):
        return biome_info(x, y, WORLD_WIDTH, WORLD_HEIGHT, self._seed)[0]

    def set_look(self, snow_patches: list, flood: int):
        self._surface.set_look(snow_patches, flood)

    def heal(self, elapsed: float, season: float, x: float, y: float, wetness: float) -> None:
        # (x, y) is the player's tile
        self._growth.prepare(self._surface.damaged_spots(), season)

        def rate_for(tile_x: int, tile_y: int) -> float:
            return self._growth.rate(tile_x, tile_y, x, y, wetness)

        self._surface.heal(elapsed, rate_for)
        for below in (self._under, self._caves):
            below.heal(elapsed, lambda tile_x, tile_y: 1.0)  # steady away from the weather

    def is_sapling(self, x: int, y: int) -> bool:
        return self._map.is_sapling(x, y)

    def get_plant_name(self, x: int, y: int):
        # The plant on a tile, or None
        plant = self._map.get_plant(x, y)
        return plant.get_name() if plant else None

    def harvest(self, x: int, y: int):
        # Removes a plant. It will grow back.
        self._map.harvest(x, y)

    # ---------- Animals ----------

    def is_loaded(self, x: int, y: int):
        return self._map.is_loaded(x, y)

    def loaded_chunks(self):
        return self._map.loaded_chunks()

    def get_tile_name(self, x: int, y: int):
        return self._map.get_tile(x, y).get_name()

    def get_height(self, x: int, y: int):
        return self._map.get_height(x, y)

    # ---------- Caves ----------

    def get_cave_state(self) -> dict:
        return self._caves.get_state()

    def load_cave_state(self, state: dict) -> None:
        self._caves.load_state(state)

    def is_wall(self, x: int, y: int) -> bool:
        return self._layer == CAVES and self._map.get_tile(x, y).is_wall()

    def is_solid_tile(self, x: int, y: int) -> bool:
        return self._map.get_tile(x, y).get_solid()

    def mine_wall(self, x: int, y: int) -> None:
        floor = FLOOR_FOR_WALL.get(self._map.get_tile(x, y).get_name())
        if floor:
            self._caves.set(x, y, floor)

    def cave_depth(self, x: int, y: int) -> float:
        # Meters below ground
        xs, ys = np.array([x]), np.array([y])
        return float(depth_field(xs, ys, WORLD_WIDTH, WORLD_HEIGHT, self._seed)[0])

    def cave_edit_count(self) -> int:
        return self._caves.edit_count()

    def cave_map(self, left: int, top: int, size: int) -> np.ndarray:
        # (size, size, 3) colors for the underground minimap, one per tile
        xs, ys = np.meshgrid(np.arange(left, left + size), np.arange(top, top + size))
        open_tiles, _, _, liquid, _ , pit = layout(xs, ys, WORLD_WIDTH, WORLD_HEIGHT, self._seed)
        colors = np.where(open_tiles[..., None], (140, 125, 105), (30, 26, 22))
        colors[liquid == POOL_WATER] = (45, 110, 200)
        colors[liquid == POOL_LAVA] = (240, 110, 30)
        colors[pit] = (95, 35, 45)
        for x, y in self._caves.get_edits():  # walls you've mined
            column, row = (x - left) % WORLD_WIDTH, (y - top) % WORLD_HEIGHT
            if column < size and row < size:
                colors[row, column] = (140, 125, 105)
        for x, y, _ in entrances_near(xs, ys, WORLD_WIDTH, WORLD_HEIGHT, self._seed):
            column, row = (x - left) % WORLD_WIDTH, (y - top) % WORLD_HEIGHT
            if 1 <= column < size - 2 and 1 <= row < size - 2:
                colors[row - 1:row + 3, column - 1:column + 3] = (255, 255, 255)  # a way out
        return colors.astype(np.uint8)

    def sites_near(self, x: int, y: int, reach: int) -> list[Site]:
        # Points of interest on the layer you're on
        return sites_near(self._layer, x, y, reach, WORLD_WIDTH, WORLD_HEIGHT, self._seed)

    def nearest_entrance(self, x: int, y: int) -> tuple[int, int] | None:
        # (east, north) tiles to the closest cave entrance within about two cells
        spots = entrances_near(np.array([x]), np.array([y]), WORLD_WIDTH, WORLD_HEIGHT, self._seed, reach=144)
        offsets = [((ex - x + WORLD_WIDTH // 2) % WORLD_WIDTH - WORLD_WIDTH // 2,
                    y - ey if abs(y - ey) <= WORLD_HEIGHT // 2 else (y - ey) % WORLD_HEIGHT) for ex, ey, _ in spots]
        return min(offsets, key=lambda o: o[0] ** 2 + o[1] ** 2, default=None)

    # ---------- Debug ----------

    def get_state(self) -> dict:
        return self._surface.get_state()

    def load_state(self, state: dict) -> None:
        self._surface.load_state(state)

    def get_underwater_state(self) -> dict:
        return self._under.get_state()

    def load_underwater_state(self, state: dict) -> None:
        self._under.load_state(state)

    def describe_water(self, pos: pygame.Vector2):
        flooded = self._map.is_flooded(int(pos.x // BLOCK_SIZE), int(pos.y // BLOCK_SIZE))
        return f"Flooded here: {'yes' if flooded else 'no'}"

    def draw_debug(self, screen : pygame.Surface, camera : Camera):
        self._renderer.draw_debug(screen, camera)

    def debug_info(self, pos: pygame.Vector2, season: float):
        tile_x, tile_y = int(pos.x // BLOCK_SIZE), int(pos.y // BLOCK_SIZE)
        tile = self._map.get_tile(tile_x, tile_y)
        loaded, drawn, memory_mb = self._renderer.chunk_stats()

        # Flip the chunk's y so it increases going up, like your coordinates
        chunk_x = tile_x // CHUNK_SIZE
        chunk_y = WORLD_HEIGHT // CHUNK_SIZE - 1 - tile_y // CHUNK_SIZE

        rock, ore = geology_at(tile_x, tile_y, WORLD_WIDTH, WORLD_HEIGHT, self._seed)

        xs, ys = np.array([tile_x]), np.array([tile_y])
        world = (xs, ys, WORLD_WIDTH, WORLD_HEIGHT, self._seed)
        temp = temperature(*world, elevation(*world), season)[0]
        rain = rainfall(*world, season)[0]

        biome, moisture, fertility = biome_info(tile_x, tile_y, WORLD_WIDTH, WORLD_HEIGHT, self._seed)

        water = self._map.get_water(tile_x, tile_y)
        water_text = "Water: none"
        if water:
            state = "frozen" if water.frozen else "swimming" if water.is_deep() else "wading"
            water_text = f"Water: {water.name()}, {water.depth:.1f} m, {state}"

        meters, steepness = self._map.get_elevation(tile_x, tile_y)
        elevation_text = f"Elevation: {meters:.0f} m, slope: {steepness:.0f} m per tile"

        near = self.nearest_entrance(tile_x, tile_y)
        entrance_text = f"Cave entrance: {near[0]} east, {near[1]} north" if near else "Cave entrance: none near"

        return [
            f"Chunk: {chunk_x}, {chunk_y}",
            f"Chunks loaded: {loaded} ({drawn} drawn)",
            f"Chunk image memory: {memory_mb:.0f} MB",
            f"Terrain: {tile.get_name()}",
            f"Terrain speed: {self.speed_at(pos):.0%}",
            f"Height: {self._map.get_height(tile_x, tile_y)}",
            f"Rock: {rock}, ore: {ore}",
            f"Season: {season:.2f}, temp: {temp:.1f} C, rain: {rain:.0f} mm/yr",
            f"Biome: {biome}, moisture: {moisture:.0%}, fertility: {fertility:.0%}",
            water_text,
            elevation_text,
            entrance_text,
        ]