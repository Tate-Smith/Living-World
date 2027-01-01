# The state of the world: tiles, plants and damage. render/map_renderer.py draws it.

import math
import random
from typing import Callable
import numpy as np
from game.core.settings import CHUNK_SIZE
from game.world.chunk import Chunk
from game.world.world_generator import generate, ALL_TERRAINS as TERRAINS
from game.world.plants import PLANTS, TUFT, SHRUB, FLOWER, LOOSE_ROCK
from game.config.simulation import SIM
from game.content.terrain import Terrain, WATER_NAMES, FRESH_WATER_NAMES, WALL_RISE
from game.world.water import WaterInfo, NO_WATER

# How long damage lasts, in "growth seconds" (damp, warm weather counts faster)
_r = SIM.recovery
SCAR_HEALS, BURN_HEALS, PLANT_REGROWS = _r.scar_heals, _r.burn_heals, _r.plant_regrows
TREE_REGROWS = _r.tree_regrows
SEED_EVERY = _r.seed_every
SEEDS_PER_ROUND = _r.seeds_per_round
MAX_PLANTED = _r.max_planted
ASH_BLOOM = _r.ash_bloom
DAMAGE_FADES = _r.damage_fades
ROCK_RETURNS = _r.rock_returns
FUEL_GROUND = ("grass", "savanna", "forest floor", "taiga", "rainforest floor")

class Map:
    def __init__(self, width: int, height: int, seed: int, generator: Callable = generate) -> None:
        self._generator: Callable = generator  # builds this layer's chunks
        self._width: int = width    # in tiles, a multiple of CHUNK_SIZE
        self._height: int = height
        self._seed: int = seed
        self._chunks: dict[tuple[int, int], Chunk] = {}    # loaded chunks only
        self._edits: dict[tuple[int, int], Terrain] = {}   # changes made in play

        # Damage is stored here, not in the chunks, so it survives unloading
        self._burnt: dict = {}      # charred tile -> age
        self._cleared: dict = {}    # tile -> [original plant id, age]
        self._scars: dict = {}      # torn-up tile -> age
        self._planted: dict = {}    # tile -> plant id that spread there
        self._seed_timer: float = 0.0
        self._damage: dict = {}  # tile -> [hits, seconds since the last one]

        self._snow_patches: list = []  # (x, y, radius, depth) of lying snow
        self._flood_level: int = 0     # 0 to 3, how far water has spread

    # ---------- Looking up single tiles ----------

    def get_tile(self, x: int, y: int) -> Terrain:
        # % wraps coordinates that go past an edge
        x, y = x % self._width, y % self._height
        chunk = self.get_chunk(x // CHUNK_SIZE, y // CHUNK_SIZE)
        return chunk.get_tiles()[y % CHUNK_SIZE][x % CHUNK_SIZE]

    def get_height(self, x: int, y: int) -> int:
        # The +1 skips the extra border around the height grid
        x, y = x % self._width, y % self._height
        chunk = self.get_chunk(x // CHUNK_SIZE, y // CHUNK_SIZE)
        return chunk.get_heights()[y % CHUNK_SIZE + 1][x % CHUNK_SIZE + 1]

    def get_elevation(self, x: int, y: int) -> tuple[float, float]:
        # (meters above sea level, rise from the tile up and to the left)
        x, y = x % self._width, y % self._height
        chunk = self.get_chunk(x // CHUNK_SIZE, y // CHUNK_SIZE)
        lx, ly = x % CHUNK_SIZE, y % CHUNK_SIZE
        steepness = math.hypot(chunk.get_slopes_x()[ly][lx], chunk.get_slopes_y()[ly][lx])
        return chunk.get_elevations()[ly][lx], steepness

    def get_depth(self, x: int, y: int) -> float:
        # Water depth in meters, 0 on land
        x, y = x % self._width, y % self._height
        chunk = self.get_chunk(x // CHUNK_SIZE, y // CHUNK_SIZE)
        return chunk.get_depths()[y % CHUNK_SIZE][x % CHUNK_SIZE]

    def get_plant(self, x: int, y: int):
        x, y = x % self._width, y % self._height
        chunk = self.get_chunk(x // CHUNK_SIZE, y // CHUNK_SIZE)
        return PLANTS[chunk.get_plants()[y % CHUNK_SIZE][x % CHUNK_SIZE]]

    def get_water(self, x: int, y: int) -> WaterInfo | None:
        # None on dry land
        x, y = x % self._width, y % self._height
        chunk = self.get_chunk(x // CHUNK_SIZE, y // CHUNK_SIZE)
        lx, ly = x % CHUNK_SIZE, y % CHUNK_SIZE
        kind, tile = chunk.get_water_kinds()[ly][lx], chunk.get_tiles()[ly][lx]
        frozen = tile.get_name() == "ice"
        if kind == NO_WATER or not (tile.is_water() or frozen):
            return None  # dry, or the tile was changed during play
        return WaterInfo(kind, chunk.get_depths()[ly][lx], frozen)

    def set(self, x: int, y: int, terrain: Terrain) -> None:
        # Saved in _edits so the change survives unloading. Loaded chunks are
        # patched in place, including neighbors that keep it in their border.
        x, y = x % self._width, y % self._height
        opens_wall = self.get_tile(x, y).is_wall() and not terrain.get_solid()
        self._edits[x, y] = terrain
        across, down = self._width // CHUNK_SIZE, self._height // CHUNK_SIZE
        near = {((x // CHUNK_SIZE + dx) % across, (y // CHUNK_SIZE + dy) % down)
                for dx in (-1, 0, 1) for dy in (-1, 0, 1)}
        for key in near:
            chunk = self._chunks.get(key)
            if chunk is None:
                continue
            x0, y0 = chunk.get_origin()
            lx = (x - x0 + self._width // 2) % self._width - self._width // 2
            ly = (y - y0 + self._height // 2) % self._height - self._height // 2
            if not (-1 <= lx <= CHUNK_SIZE and -1 <= ly <= CHUNK_SIZE):
                continue
            if opens_wall:
                chunk.get_heights()[ly + 1][lx + 1] -= WALL_RISE
            if 0 <= lx < CHUNK_SIZE and 0 <= ly < CHUNK_SIZE:
                chunk.get_tiles()[ly][lx] = terrain
            chunk.request_redraw(now=True)

    def edit_count(self) -> int:
        return len(self._edits)

    def get_edits(self) -> dict[tuple[int, int], Terrain]:
        return self._edits

    def is_scarred(self, x: int, y: int) -> bool:
        return (x, y) in self._scars

    def is_burnt(self, x: int, y: int) -> bool:
        return (x, y) in self._burnt

    # ---------- Loading and unloading chunks ----------

    def wrap_chunk(self, cx: int, cy: int) -> tuple[int, int]:
        return cx % (self._width // CHUNK_SIZE), cy % (self._height // CHUNK_SIZE)

    def get_chunk(self, cx: int, cy: int) -> Chunk:
        # Returns a loaded chunk, generating it first if needed
        key = self.wrap_chunk(cx, cy)
        if key not in self._chunks:
            self._chunks[key] = self._generate_chunk(*key)
        return self._chunks[key]

    def peek_chunk(self, cx: int, cy: int) -> Chunk | None:
        # Never generates anything
        return self._chunks.get(self.wrap_chunk(cx, cy))

    def unload_except(self, wanted: set) -> None:
        for key in list(self._chunks):  # list() lets us delete while looping
            if key not in wanted:
                del self._chunks[key]

    def is_loaded(self, x: int, y: int) -> bool:
        x, y = x % self._width, y % self._height
        return (x // CHUNK_SIZE, y // CHUNK_SIZE) in self._chunks

    def loaded_chunks(self) -> set:
        return set(self._chunks)

    def _generate_chunk(self, cx: int, cy: int) -> Chunk:
        x0, y0 = cx * CHUNK_SIZE, cy * CHUNK_SIZE  # top-left tile of the chunk

        # Every tile in the chunk, plus one extra on each side for ledge edges
        xs, ys = np.meshgrid(np.arange(x0 - 1, x0 + CHUNK_SIZE + 1), np.arange(y0 - 1, y0 + CHUNK_SIZE + 1))
        ids, heights, plants, kinds, depths, ground = self._generator(xs, ys, self._width, self._height, self._seed)

        # Trim the border, then turn ids into Terrain objects
        tiles = [[TERRAINS[i] for i in row] for row in ids[1:-1, 1:-1].tolist()]

        # Re-apply any changes made here earlier, including in the height border
        heights_list = heights.tolist()
        if self._edits:
            for ly in range(-1, CHUNK_SIZE + 1):
                for lx in range(-1, CHUNK_SIZE + 1):
                    terrain = self._edits.get(((x0 + lx) % self._width, (y0 + ly) % self._height))
                    if terrain is None:
                        continue
                    if TERRAINS[ids[ly + 1, lx + 1]].is_wall() and not terrain.get_solid():
                        heights_list[ly + 1][lx + 1] -= WALL_RISE
                    if 0 <= lx < CHUNK_SIZE and 0 <= ly < CHUNK_SIZE:
                        tiles[ly][lx] = terrain

        # Damaged tiles show whatever has grown back so far
        for y in range(CHUNK_SIZE):
            for x in range(CHUNK_SIZE):
                spot = (x0 + x, y0 + y)
                made = PLANTS[plants[y + 1, x + 1]]
                if made and made.is_scenery():
                    continue  # old damage never hides entrances or lights
                if spot in self._planted:
                    plants[y + 1, x + 1] = self._planted[spot]
                if spot in self._cleared:
                    # +1 because plants still has its border here
                    plants[y + 1, x + 1] = 0 if spot in self._burnt else self._stage(self._cleared[spot])
        # Slope in meters per tile, east-west and north-south. Underwater walls have no height (NaN).
        slope_x = np.nan_to_num((ground[1:-1, 2:] - ground[1:-1, :-2]) / 2)
        slope_y = np.nan_to_num((ground[2:, 1:-1] - ground[:-2, 1:-1]) / 2)
        return Chunk(x0, y0, tiles, heights_list, plants[1:-1, 1:-1].tolist(), kinds[1:-1, 1:-1].tolist(),
                     depths[1:-1, 1:-1].tolist(), np.nan_to_num(ground[1:-1, 1:-1]).tolist(),
                     slope_x.tolist(), slope_y.tolist())
    
    # ---------- Storm damage and fire ----------

    def damage(self, x: float, y: float, radius: int, level: int) -> None:
        # Tears up plants and ground in a circle
        changed: set = set()
        for tx in range(int(x) - radius, int(x) + radius + 1):
            for ty in range(int(y) - radius, int(y) + radius + 1):
                if (tx - x) ** 2 + (ty - y) ** 2 > radius ** 2:
                    continue  # outside the circle
                wx, wy = tx % self._width, ty % self._height
                chunk = self._chunks.get((wx // CHUNK_SIZE, wy // CHUNK_SIZE))
                if chunk is None:
                    continue  # only loaded land can be damaged
                lx, ly = wx % CHUNK_SIZE, wy % CHUNK_SIZE

                plant = PLANTS[chunk.get_plants()[ly][lx]]
                if plant and not plant.is_mineral():
                    chance = 0.25 * (level - 1) if plant.is_solid() else 0.25 * level
                    if random.random() < chance:
                        self._remove_plant(chunk, wx, wy)
                        changed.add(chunk)

                wet = chunk.get_tiles()[ly][lx].get_name() in WATER_NAMES + ("lava",)
                if (not wet and (wx, wy) not in self._scars and random.random() < 0.15 * (level - 1)):
                    self._scars[wx, wy] = 0.0
                    changed.add(chunk)
        for chunk in changed:
            chunk.request_redraw(now=True)

    def get_fuel(self, x: int, y: int) -> float:
        # 1 = a plant to burn, 0.5 = bare grassy ground, 0 = can't burn
        wx, wy = x % self._width, y % self._height
        chunk = self._chunks.get((wx // CHUNK_SIZE, wy // CHUNK_SIZE))
        if chunk is None or (wx, wy) in self._burnt:
            return 0.0  # fire only spreads through loaded land
        lx, ly = wx % CHUNK_SIZE, wy % CHUNK_SIZE
        ground = chunk.get_tiles()[ly][lx].get_name()
        plant = PLANTS[chunk.get_plants()[ly][lx]]
        if plant and plant.is_mineral():
            return 0.0  # rock doesn't burn
        if plant and ground not in WATER_NAMES:
            return 1.0
        return 0.5 if ground in FUEL_GROUND else 0.0

    def burn(self, x: int, y: int) -> None:
        wx, wy = x % self._width, y % self._height
        chunk = self._chunks.get((wx // CHUNK_SIZE, wy // CHUNK_SIZE))
        if chunk is None:
            return
        self._burnt[wx, wy] = 0.0
        self._remove_plant(chunk, wx, wy)
        chunk.add_burn(wx % CHUNK_SIZE, wy % CHUNK_SIZE)

    # ---------- Flooding and snow ----------

    def set_look(self, snow_patches: list, flood: int) -> None:
        self._snow_patches, self._flood_level = snow_patches, flood

    def get_flood_level(self) -> int:
        return self._flood_level

    def is_flooded(self, x: int, y: int) -> bool:
        # Flat ground near a river or lake goes under in heavy rain
        reach = self._flood_level
        if reach == 0:
            return False
        x, y = x % self._width, y % self._height
        chunk = self._chunks.get((x // CHUNK_SIZE, y // CHUNK_SIZE))
        if chunk is None:
            return False
        lx, ly = x % CHUNK_SIZE, y % CHUNK_SIZE
        if chunk.get_tiles()[ly][lx].get_name() in WATER_NAMES:
            return False  # already water
        height = chunk.get_heights()[ly + 1][lx + 1]

        for dx in range(-reach, reach + 1):
            for dy in range(-reach, reach + 1):
                wx, wy = (x + dx) % self._width, (y + dy) % self._height
                near = self._chunks.get((wx // CHUNK_SIZE, wy // CHUNK_SIZE))
                if near is None:
                    continue
                nx, ny = wx % CHUNK_SIZE, wy % CHUNK_SIZE
                if (near.get_tiles()[ny][nx].get_name() in FRESH_WATER_NAMES and near.get_heights()[ny + 1][nx + 1] == height):
                    return True
        return False

    def snow_at(self, x: int, y: int) -> float:
        # Snow depth on one tile, 0 to 1
        best = 0.0
        for px, py, radius, depth in self._snow_patches:
            # Shortest distance on a wrapping world
            dx = (x - px + self._width / 2) % self._width - self._width / 2
            dy = (y - py + self._height / 2) % self._height - self._height / 2
            edge = 1 - math.hypot(dx, dy) / radius
            best = max(best, depth * min(1.0, edge * 4))
        return best

    # ---------- Succession and harvesting ----------

    def _stage(self, entry: list) -> int:
        # Which plant stands on a cleared tile at this age (0 = nothing yet)
        original, age = entry
        if original == LOOSE_ROCK:
            return original if age >= ROCK_RETURNS else 0
        if PLANTS[original].is_mineral():
            return 0  # mined rock stays mined
        if not PLANTS[original].is_solid():  # small plants just come back
            return original if age >= PLANT_REGROWS else 0
        # Trees (and cacti) go through stages
        if age >= TREE_REGROWS:
            return original
        if age >= TREE_REGROWS * 2 / 3:
            return SHRUB
        return TUFT if age >= TREE_REGROWS / 3 else 0

    def _remove_plant(self, chunk: Chunk, x: int, y: int) -> None:
        self._damage.pop((x, y), None)  # whatever stood here is gone
        # (x, y) is already wrapped. Remembers what should grow back.
        lx, ly = x % CHUNK_SIZE, y % CHUNK_SIZE
        current = chunk.get_plants()[ly][lx]
        if not current:
            return
        # If this is a young shrub on an old tree's spot, keep "tree"
        original = self._cleared[x, y][0] if (x, y) in self._cleared else current
        self._cleared[x, y] = [original, 0.0]  # age starts again
        chunk.get_plants()[ly][lx] = 0

    def harvest(self, x: int, y: int) -> None:
        x, y = x % self._width, y % self._height
        chunk = self.get_chunk(x // CHUNK_SIZE, y // CHUNK_SIZE)
        self._remove_plant(chunk, x, y)
        chunk.request_redraw(now=True)

    def damaged_spots(self) -> list[tuple[int, int]]:
        return [*self._scars, *self._burnt, *self._cleared]

    def is_sapling(self, x: int, y: int) -> bool:
        # True if a tree is still regrowing on this tile
        spot = (x % self._width, y % self._height)
        return spot in self._cleared and PLANTS[self._cleared[spot][0]].is_solid()

    def heal(self, elapsed: float, rate_for: Callable[[int, int], float]) -> None:
        # Ages the damage at each tile's own local rate
        redraw: set = set()
        charred = set(self._burnt)  # to see which tiles finish healing now

        # Scars and char marks simply disappear
        for marks, limit in ((self._scars, SCAR_HEALS), (self._burnt, BURN_HEALS)):
            for spot in list(marks):
                marks[spot] += elapsed * rate_for(*spot)
                if marks[spot] >= limit:
                    del marks[spot]
                    redraw.add(spot)

        # Cleared plants grow back in stages
        for spot, entry in list(self._cleared.items()):
            # Loose rocks return at a steady rate, even where it's freezing
            entry[1] += elapsed * (1.0 if entry[0] == LOOSE_ROCK else rate_for(*spot))
            if spot in self._burnt:
                continue  # nothing grows until the char is gone
            stage = self._stage(entry)
            if stage == entry[0]:  # fully grown back, so stop tracking it
                del self._cleared[spot]
            chunk = self._chunks.get((spot[0] // CHUNK_SIZE, spot[1] // CHUNK_SIZE))
            if chunk is None:
                continue  # it'll be correct when the chunk is generated again
            lx, ly = spot[0] % CHUNK_SIZE, spot[1] % CHUNK_SIZE
            if chunk.get_plants()[ly][lx] != stage:
                chunk.get_plants()[ly][lx] = stage
                redraw.add(spot)

        for spot in charred - set(self._burnt):
            self._bloom(spot, redraw)

        self._seed_timer += elapsed
        while self._seed_timer >= SEED_EVERY:
            self._seed_timer -= SEED_EVERY
            for _ in range(SEEDS_PER_ROUND):
                self._spread(rate_for)

        for x, y in redraw:  # not urgent, so they're redrawn one per frame
            chunk = self._chunks.get((x // CHUNK_SIZE, y // CHUNK_SIZE))
            if chunk is not None:
                chunk.request_redraw(now=False)

        for spot, damage in list(self._damage.items()):
            damage[1] += elapsed
            if damage[1] >= DAMAGE_FADES:
                del self._damage[spot]

    def _bloom(self, spot: tuple, redraw: set) -> None:
        # Ash feeds the soil: flowers come up on some freshly healed ground
        chunk = self._chunks.get((spot[0] // CHUNK_SIZE, spot[1] // CHUNK_SIZE))
        if chunk is None or spot in self._cleared or len(self._planted) >= MAX_PLANTED:
            return
        lx, ly = spot[0] % CHUNK_SIZE, spot[1] % CHUNK_SIZE
        if chunk.get_tiles()[ly][lx].get_name() in FUEL_GROUND and random.random() < ASH_BLOOM:
            self._planted[spot] = FLOWER
            chunk.get_plants()[ly][lx] = FLOWER
            redraw.add(spot)

    def _spread(self, rate_for: Callable[[int, int], float]) -> None:
        # One seed: a random plant tries to reach the ground next to it
        if not self._chunks or len(self._planted) >= MAX_PLANTED:
            return
        (cx, cy), chunk = random.choice(list(self._chunks.items()))
        plants, tiles, heights = chunk.get_plants(), chunk.get_tiles(), chunk.get_heights()
        x, y = random.randrange(CHUNK_SIZE), random.randrange(CHUNK_SIZE)
        parent = plants[y][x]
        if not parent or PLANTS[parent].is_mineral():
            return

        nx, ny = x + random.choice((-1, 0, 1)), y + random.choice((-1, 0, 1))
        if not (0 <= nx < CHUNK_SIZE and 0 <= ny < CHUNK_SIZE):
            return
        spot = (cx * CHUNK_SIZE + nx, cy * CHUNK_SIZE + ny)
        ground = tiles[ny][nx].get_name()
        if (plants[ny][nx] or spot in self._cleared or spot in self._burnt or spot in self._scars
                or ground != tiles[y][x].get_name()  # each plant keeps to its habitat
                or ground not in FUEL_GROUND + ("wetland",) or heights[ny + 1][nx + 1] != heights[y + 1][x + 1]):
            return

        # Don't let it grow into a solid wall: look at the tiles around
        around = [plants[j][i] for j in range(max(0, ny - 1), min(CHUNK_SIZE, ny + 2))
                  for i in range(max(0, nx - 1), min(CHUNK_SIZE, nx + 2)) if plants[j][i]]
        trees = sum(PLANTS[p].is_solid() for p in around)
        if len(around) > 3 or (PLANTS[parent].is_solid() and trees > 1):
            return

        if random.random() >= rate_for(*spot):
            return  # too cold or dry for this seed to take

        # A seedling is just a cleared tile that will grow into this plant
        self._planted[spot] = parent
        self._cleared[spot] = [parent, 0.0]

    def get_hits(self, x: int, y: int) -> int:
        return self._damage.get((x % self._width, y % self._height), [0, 0.0])[0]

    def hit_plant(self, x: int, y: int) -> int:
        # Records one hit and returns the total
        hits = self.get_hits(x, y) + 1
        self._damage[x % self._width, y % self._height] = [hits, 0.0]
        return hits

    # -------- Saving --------

    def get_state(self) -> dict:
        # Only what differs from the freshly generated world
        return {
            "edits": [[x, y, terrain.get_name()] for (x, y), terrain in self._edits.items()],
            "burnt": [[x, y, age] for (x, y), age in self._burnt.items()],
            "scars": [[x, y, age] for (x, y), age in self._scars.items()],
            "cleared": [[x, y, plant, age] for (x, y), (plant, age) in self._cleared.items()],
            "planted": [[x, y, plant] for (x, y), plant in self._planted.items()],
            "damage": [[x, y, hits, idle] for (x, y), (hits, idle) in self._damage.items()],
        }

    def load_state(self, state: dict) -> None:
        terrains = {terrain.get_name(): terrain for terrain in TERRAINS}
        self._edits = {(x, y): terrains[name] for x, y, name in state["edits"]}
        self._burnt = {(x, y): age for x, y, age in state["burnt"]}
        self._scars = {(x, y): age for x, y, age in state["scars"]}
        self._cleared = {(x, y): [plant, age] for x, y, plant, age in state["cleared"]}
        self._planted = {(x, y): plant for x, y, plant in state["planted"]}
        # .get, because older saves don't have this
        self._damage = {(x, y): [hits, idle] for x, y, hits, idle in state.get("damage", [])}
        # Throw away chunks made before loading, so they're rebuilt with changes
        self._chunks.clear()