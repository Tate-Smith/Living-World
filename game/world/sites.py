# Finds points of interest. Each is worked out from the seed, so nothing is
# stored until you discover it.

import math
import random
from dataclasses import dataclass
from functools import lru_cache
import numpy as np
from game.config.world import active
from game.content.ores import ORES
from game.content.plants import CAVE_ENTRANCE, ENTRANCE_SMALL, ENTRANCE_LARGE
from game.content.sites import SiteType, SITES, SITE_TYPES
from game.world.cave_generator import generate_surface, generate_caves, layout, entrances_near
from game.world.geology import make_volcanoes, wrapped
from game.world.layers import SURFACE, CAVES
from game.world.water import NO_WATER, OCEAN
from game.world.world_generator import generate, ALL_TERRAINS

MARGIN: int = 40  # tiles kept from a cell's edge

@dataclass(frozen=True)
class Site:
    kind: str
    x: int
    y: int

    def key(self) -> str:
        return f"{self.kind}:{self.x}:{self.y}"

def _pick(mask: np.ndarray, score: np.ndarray, xs: np.ndarray, ys: np.ndarray) -> tuple[int, int] | None:
    # The matching spot with the best score
    if not mask.any():
        return None
    row, column = np.unravel_index(np.argmax(np.where(mask, score, -np.inf)), mask.shape)
    return int(xs[row, column]), int(ys[row, column])

def _search(site: SiteType, x: int, y: int, world_w: int, world_h: int, seed: int) -> tuple[int, int] | None:
    # Looks around (x, y) for a tile that suits this kind of site
    step = 1 if site.finder in ("ore", "cave") else 4
    half = 20 if step == 1 else 48
    xs, ys = np.meshgrid(np.arange(x - half, x + half, step), np.arange(y - half, y + half, step))
    middle = -np.hypot(xs - x, ys - y)  # higher = nearer the middle

    if site.finder == "cave":
        open_tiles, _, depth, liquid, _, pit = layout(xs, ys, world_w, world_h, seed)
        return _pick(open_tiles & (liquid == 0) & ~pit & (depth >= site.minimum), middle, xs, ys)

    ids, _, plants, kinds, depths, ground = generate(xs, ys, world_w, world_h, seed)
    if site.finder == "sea":
        return _pick((kinds == OCEAN) & (depths >= site.minimum), depths, xs, ys)
    allowed = [i for i, t in enumerate(ALL_TERRAINS)
               if not t.get_solid() and (not site.grounds or t.get_name() in site.grounds)]
    mask = (kinds == NO_WATER) & np.isin(ids, allowed) & (ground >= site.minimum)
    if site.finder == "ore":
        mask &= np.isin(plants, [ore.plant for ore in ORES])
    return _pick(mask, ground if site.highest else middle, xs, ys)

@lru_cache(maxsize=8192)
def site_in(kind: str, cell_x: int, cell_y: int, world_w: int, world_h: int, seed: int) -> Site | None:
    site, config = SITE_TYPES[kind], active().sites
    rng = random.Random(f"{seed} site {kind} {cell_x} {cell_y}")
    if rng.random() > site.chance * config.chance_scale:
        return None
    size = int(site.cell * config.spacing_scale)
    x = cell_x * size + rng.randrange(MARGIN, size - MARGIN)
    y = cell_y * size + rng.randrange(MARGIN, size - MARGIN)
    spot = _search(site, x, y, world_w, world_h, seed)
    return Site(kind, spot[0] % world_w, spot[1] % world_h) if spot else None

def sites_near(layer: str, x: int, y: int, reach: int, world_w: int, world_h: int, seed: int,
               kinds: tuple[SiteType, ...] = SITES) -> list[Site]:
    # Sites on this layer within `reach` tiles (a square) of (x, y)
    found: list[Site] = []
    for site in kinds:
        if site.layer != layer:
            continue
        if site.finder == "volcano":
            found += [Site(site.key, vx, vy) for vx, vy, _, sea in make_volcanoes(world_w, world_h, seed) if not sea]
        elif site.finder == "mouth":
            xs, ys = np.array([x - reach, x + reach]), np.array([y - reach, y + reach])
            found += [Site(site.key, ex, ey) for ex, ey, size in entrances_near(xs, ys, world_w, world_h, seed)
                      if size == 2]
        else:
            size = int(site.cell * active().sites.spacing_scale)
            across, down = math.ceil(world_w / size), math.ceil(world_h / size)
            for cy in range((y - reach) // size, (y + reach) // size + 1):
                for cx in range((x - reach) // size, (x + reach) // size + 1):
                    spot = site_in(site.key, cx % across, cy % down, world_w, world_h, seed)
                    if spot:
                        found.append(spot)
    return [s for s in found
            if abs(wrapped(s.x - x, world_w)) <= reach and abs(wrapped(s.y - y, world_h)) <= reach]

def _add_landmarks(layer: str, xs: np.ndarray, ys: np.ndarray, world_w: int, world_h: int, seed: int,
                   plants: np.ndarray) -> np.ndarray:
    x, y = (int(xs.min()) + int(xs.max())) // 2, (int(ys.min()) + int(ys.max())) // 2
    reach = int(xs.max() - xs.min()) // 2 + 2
    marked = tuple(site for site in SITES if site.landmark and site.layer == layer)
    entrances = (CAVE_ENTRANCE, ENTRANCE_SMALL, ENTRANCE_LARGE)
    for spot in sites_near(layer, x, y, reach, world_w, world_h, seed, marked):
        dx, dy = wrapped(xs - spot.x, world_w), wrapped(ys - spot.y, world_h)
        near = (np.abs(dx) <= 1) & (np.abs(dy) <= 1) & ~np.isin(plants, entrances)
        plants = np.where(near, 0, plants)
        plants = np.where(near & (dx == 0) & (dy == 0), SITE_TYPES[spot.kind].landmark, plants)
    return plants

def generate_surface_sites(xs: np.ndarray, ys: np.ndarray, world_w: int, world_h: int,
                           seed: int) -> tuple[np.ndarray, ...]:
    ids, heights, plants, kinds, depths, ground = generate_surface(xs, ys, world_w, world_h, seed)
    plants = _add_landmarks(SURFACE, xs, ys, world_w, world_h, seed, plants)
    return ids, heights, plants, kinds, depths, ground

def generate_cave_sites(xs: np.ndarray, ys: np.ndarray, world_w: int, world_h: int,
                        seed: int) -> tuple[np.ndarray, ...]:
    ids, heights, plants, kinds, depths, ground = generate_caves(xs, ys, world_w, world_h, seed)
    plants = _add_landmarks(CAVES, xs, ys, world_w, world_h, seed, plants)
    return ids, heights, plants, kinds, depths, ground