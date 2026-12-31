# Builds the underwater layer. It starts from the surface world, so coastlines
# and depths always match.

import numpy as np
from game.config.world import active
from game.content.floors import FLOORS, DEEP_LIGHTS
from game.content.terrain import SHORE_WALL
from game.world.world_generator import generate, ALL_TERRAINS
from game.world.water import NO_WATER, KIND_NAMES
from game.world.geology import noise_layer, volcano_distance
from game.world.noise import _lattice

WALL_HEIGHT: int = 10000  # taller than any floor, so every wall casts the same shadow

def generate_underwater(xs: np.ndarray, ys: np.ndarray, world_w: int, world_h: int,
                        seed: int) -> tuple[np.ndarray, ...]:
    # Returns the same six layers as generate()
    config = active().seabed
    _, _, _, kinds, depths, ground = generate(xs, ys, world_w, world_h, seed)
    wet = kinds != NO_WATER
    bed = ground - depths  # depths are 0 on land, so walls stay at ground height

    found = {
        "outcrop": noise_layer(xs, ys, world_w, world_h, config.outcrop_size, seed + 1400, 3) > config.outcrop_threshold,
        "volcano": volcano_distance(xs, ys, world_w, world_h, seed) < 1.0,
    }
    roll = _lattice(np.mod(xs, world_w), np.mod(ys, world_h), seed + 1410)  # one number per tile
    ids = np.full(xs.shape, ALL_TERRAINS.index(SHORE_WALL))
    plants = np.zeros(xs.shape, dtype=int)
    unclaimed = wet.copy()
    for floor in FLOORS:
        match = unclaimed & (depths <= floor.max_depth)
        match &= np.isin(kinds, [KIND_NAMES.index(kind) for kind in floor.kinds])
        if floor.needs:
            match &= found[floor.needs]
        unclaimed &= ~match
        ids = np.where(match, ALL_TERRAINS.index(floor.terrain), ids)
        low = 0.0
        for plant, share in floor.plants:
            plants = np.where(match & (roll >= low) & (roll < low + share), plant, plants)
            low += share

    glow_roll = _lattice(np.mod(xs, world_w), np.mod(ys, world_h), seed + 1420)
    low = 0.0
    for light in DEEP_LIGHTS:
        match = wet & (plants == 0) & (depths >= light.min_depth) & (glow_roll >= low) & (glow_roll < low + light.share)
        if light.needs:
            match &= found[light.needs]
        plants = np.where(match, light.plant, plants)
        low += light.share

    heights = np.where(wet, np.floor(bed / config.floor_level_meters), WALL_HEIGHT).astype(int)
    # No height for walls, so the land above never changes how the floor is lit
    return ids, heights, plants, kinds, depths, np.where(wet, bed, np.nan)