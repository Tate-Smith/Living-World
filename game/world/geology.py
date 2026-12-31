# Geology: tectonic plates, the boundaries between them, rock types and ores.

from functools import lru_cache
import numpy as np
from game.world.noise import fractal_noise
from game.world.continents import continentalness
from game.world.cache import remember
from game.config.world import active

# Rock type ids (positions in ROCK_NAMES)
SANDSTONE, LIMESTONE, GRANITE, METAMORPHIC, BASALT = range(5)
ROCK_NAMES = ["sandstone", "limestone", "granite", "metamorphic", "basalt"]

# Ore ids (positions in ORE_NAMES). 0 means no deposit.
NOTHING, COAL, IRON, COPPER, GOLD = range(5)
ORE_NAMES = ["none", "coal", "iron", "copper", "gold"]

def noise_layer(xs: np.ndarray, ys: np.ndarray, world_w: int, world_h: int, size: int, seed: int, octaves: int):
    # Noise whose largest features are about `size` tiles across
    cells = max(4, world_w // size)
    return fractal_noise(xs, ys, world_w, world_h, cells, seed, octaves)

@lru_cache
def make_plates(world_w: int, world_h: int, seed: int):
    count = active().geology.plate_count
    # Picks each plate's center and drift direction. lru_cache remembers the
    # result, so this runs once instead of once per chunk.
    rng = np.random.default_rng(seed)
    centers = rng.random((count, 2)) * (world_w, world_h)
    angles = rng.random(count) * 2 * np.pi
    speeds = 0.5 + 0.5 * rng.random(count)
    drifts = np.stack([np.cos(angles), np.sin(angles)], axis=1) * speeds[:, None]
    return centers, drifts

def wrapped(delta: np.ndarray, size: int):
    # Shortest way between two points on a wrapping axis
    return delta - size * np.round(delta / size)

@remember
def boundaries(xs: np.ndarray, ys: np.ndarray, world_w: int, world_h: int, seed: int):
    # Returns (uplift, rift), each from 0 to 1.
    #   uplift: near a boundary where plates push together
    #   rift:   near a boundary where plates pull apart
    centers, drifts = make_plates(world_w, world_h, seed)

    # "Warp" the coordinates with noise so boundaries wiggle instead of
    # being straight lines
    amount = world_w * 0.12
    wx = xs + (noise_layer(xs, ys, world_w, world_h, 2048, seed + 700, 4) - 0.5) * amount
    wy = ys + (noise_layer(xs, ys, world_w, world_h, 2048, seed + 710, 4) - 0.5) * amount

    # Distance from every tile to every plate center
    dist = np.stack([np.hypot(wrapped(wx - cx, world_w), wrapped(wy - cy, world_h)) for cx, cy in centers])

    # weight is 1 for the plate you're on, and fades to 0 for plates whose
    # center is more than `width` further away than that one
    width = min(600, world_w // 10)
    weight = np.clip(1 - (dist - dist.min(axis=0)) / width, 0, 1)

    uplift = np.zeros(xs.shape)
    rift = np.zeros(xs.shape)
    for i in range(len(centers)):
        for j in range(i + 1, len(centers)):
            # Direction from plate i to plate j
            dx = wrapped(centers[j, 0] - centers[i, 0], world_w)
            dy = wrapped(centers[j, 1] - centers[i, 1], world_h)
            length = np.hypot(dx, dy)
            # Positive = moving toward each other, negative = moving apart
            push = ((drifts[i, 0] - drifts[j, 0]) * dx + (drifts[i, 1] - drifts[j, 1]) * dy) / length

            # Only large where BOTH plates are close, meaning on their boundary
            near = weight[i] * weight[j]
            uplift = np.maximum(uplift, near * np.clip(push, 0, 1))
            rift = np.maximum(rift, near * np.clip(-push, 0, 1))
    return uplift, rift

@lru_cache
def make_volcanoes(world_w: int, world_h: int, seed: int):
    # Chooses where the volcanoes are, once. Returns (x, y, radius, in_sea).
    rng = np.random.default_rng(seed + 720)
    xs = rng.integers(0, world_w, 6000)  # random candidate spots
    ys = rng.integers(0, world_h, 6000)
    uplift, _ = boundaries(xs, ys, world_w, world_h, seed)
    continent = continentalness(xs, ys, world_w, world_h, seed)

    chosen = []
    land_left, sea_left = active().geology.land_volcanoes, active().geology.sea_volcanoes
    for x, y, up, c in zip(xs.tolist(), ys.tolist(), uplift, continent):
        on_land = c > 0.58 and land_left > 0
        in_sea = c < 0.44 and sea_left > 0
        if up < 0.5 or not (on_land or in_sea):
            continue  # only deep inland or open sea, on colliding plates
        # Keep them apart so their cones don't overlap
        if any(np.hypot(wrapped(x - v[0], world_w), wrapped(y - v[1], world_h))
               < world_w // 12 for v in chosen):
            continue
        radius = 300 if in_sea else int(rng.integers(160, 260))
        chosen.append((x, y, min(radius, world_w // 25), bool(in_sea)))
        if in_sea:
            sea_left -= 1
        else:
            land_left -= 1
    return chosen

@remember
def volcano_distance(xs: np.ndarray, ys: np.ndarray, world_w: int, world_h: int,
                     seed: int):
    # For each tile: distance to a volcano as a fraction of its radius.
    # 0 = center of the crater, 1 = foot of the cone or farther.
    q = np.ones(xs.shape)
    # A little noise so the cones aren't perfect circles
    wobble = 0.85 + 0.3 * noise_layer(xs, ys, world_w, world_h, 64, seed + 725, 2)
    for x, y, radius, _ in make_volcanoes(world_w, world_h, seed):
        dist = np.hypot(wrapped(xs - x, world_w), wrapped(ys - y, world_h))
        q = np.minimum(q, dist * wobble / radius)
    return q

def add_volcanoes(elev: np.ndarray, xs: np.ndarray, ys: np.ndarray, world_w: int, world_h: int, seed: int, peaks: list):
    # Returns elevation with the cones and craters added.
    # peaks holds one rim height per volcano, in the same order as make_volcanoes.
    wobble = 0.85 + 0.3 * noise_layer(xs, ys, world_w, world_h, 64, seed + 725, 2)
    for (x, y, radius, in_sea), peak in zip(make_volcanoes(world_w, world_h, seed), peaks):
        q = np.hypot(wrapped(xs - x, world_w), wrapped(ys - y, world_h)) * wobble / radius

        # shape blends from the normal ground (0) to the peak height (1).
        # Everything inside q = 0.15 is 1, so the summit starts perfectly flat.
        shape = np.clip(1 - np.maximum(q, 0.15), 0, 1) / 0.85
        if not in_sea:
            shape = shape ** 1.5  # land cones get steeper toward the top
        elev = np.where(q <= 0.15, peak, elev + (peak - elev) * shape)

        # Crater: walls between q = 0.15 and 0.09, then a flat 200 m deep floor
        elev = elev - np.clip((0.15 - q) / 0.06, 0, 1) * 200
    return elev

def province(xs: np.ndarray, ys: np.ndarray, world_w: int, world_h: int, seed: int):
    # Large regions of bedrock, as a smooth 0 to 1 value
    return noise_layer(xs, ys, world_w, world_h, 1500, seed + 730, 3)

def rock_types(xs: np.ndarray, ys: np.ndarray, world_w: int, world_h: int, seed: int, continent: np.ndarray):
    # Which rock is under each tile
    uplift, rift = boundaries(xs, ys, world_w, world_h, seed)
    q = volcano_distance(xs, ys, world_w, world_h, seed)
    p = province(xs, ys, world_w, world_h, seed)

    rock = np.digitize(p, [0.45, 0.55])                 # sandstone, limestone, granite
    rock = np.where(uplift > 0.35, METAMORPHIC, rock)   # squeezed by collisions
    volcanic = (q < 0.6) | (rift > 0.35) | (continent < 0.46)  # or sea floor
    return np.where(volcanic, BASALT, rock)

# The rock each ore forms in
ORE_HOSTS: dict[int, tuple[int, ...]] = {COAL: (SANDSTONE,), IRON: (LIMESTONE, SANDSTONE),
                                         COPPER: (BASALT, GRANITE), GOLD: (METAMORPHIC, GRANITE)}

def ores(xs: np.ndarray, ys: np.ndarray, world_w: int, world_h: int, seed: int, rock: np.ndarray):
    # Which ore deposit is in each tile. Each ore only forms in certain rock.
    result = np.zeros(xs.shape, dtype=int)
    g = active().geology
    thresholds = (g.coal_threshold, g.iron_threshold, g.copper_threshold, g.gold_threshold)
    for (ore, hosts), threshold in zip(ORE_HOSTS.items(), thresholds):
        # Each ore has its own noise, and deposits are the highest patches
        n = noise_layer(xs, ys, world_w, world_h, 48, seed + 800 + ore * 10, 2)
        result = np.where((n > threshold) & np.isin(rock, hosts), ore, result)
    return result

def geology_at(x: int, y: int, world_w: int, world_h: int, seed: int):
    # Rock and ore names for one tile, for the debug overlay
    xs, ys = np.array([x]), np.array([y])
    continent = continentalness(xs, ys, world_w, world_h, seed)
    rock = rock_types(xs, ys, world_w, world_h, seed, continent)
    ore = ores(xs, ys, world_w, world_h, seed, rock)
    return ROCK_NAMES[rock[0]], ORE_NAMES[ore[0]]