# Puts boulders and ore outcrops on the map, using the world's geology

import numpy as np
from game.world.geology import rock_types, ores, COAL, IRON, COPPER, GOLD
from game.world.continents import continentalness
from game.world.noise import _lattice
from game.world.plants import BOULDER, COAL_ORE, IRON_ORE, COPPER_ORE, GOLD_ORE, LOOSE_ROCK
from game.world.terrain import WATER, DEEP_WATER, LAKE, RIVER, ICE, LAVA, SAND, ROCK, VOLCANIC

ORE_PLANTS = {COAL: COAL_ORE, IRON: IRON_ORE, COPPER: COPPER_ORE, GOLD: GOLD_ORE}
NO_ROCKS = (WATER, DEEP_WATER, LAKE, RIVER, ICE, LAVA, SAND)

# Share of tiles inside a deposit that get an outcrop (lower = sparser)
ORE_SHARE = {COAL: 0.05, IRON: 0.04, COPPER: 0.035, GOLD: 0.01}
BARE_ROCK_SHARE = 0.05  # boulders on rocky ground
LOOSE_SHARE = 0.003     # the odd boulder elsewhere
PEBBLE_SHARE = 0.006       # loose rocks on ordinary ground
ROCKY_PEBBLE_SHARE = 0.04  # more of them on rocky ground

def place_minerals(xs: np.ndarray, ys: np.ndarray, world_w: int, world_h: int, seed: int, ids: np.ndarray, plants: np.ndarray, terrains: list):
    # Returns the plant ids with minerals added. terrains turns ids into Terrain.
    where = (xs, ys, world_w, world_h, seed)
    rock = rock_types(*where, continentalness(*where))
    ore = ores(*where, rock)
    roll = _lattice(np.mod(xs, world_w), np.mod(ys, world_h), seed + 1150)  # one number per tile

    dry = ~np.isin(ids, [terrains.index(t) for t in NO_ROCKS])
    rocky = np.isin(ids, [terrains.index(ROCK), terrains.index(VOLCANIC)])

    # Boulders first, then ores on top of them inside deposits
    share = np.where(rocky, BARE_ROCK_SHARE, LOOSE_SHARE)
    plants = np.where(dry & (roll < share), BOULDER, plants)
    for ore_id, plant_id in ORE_PLANTS.items():
        plants = np.where(dry & (ore == ore_id) & (roll < ORE_SHARE[ore_id]), plant_id, plants)

    # Loose rocks only go on empty tiles, so they never replace a tree or ore
    pebble_roll = _lattice(np.mod(xs, world_w), np.mod(ys, world_h), seed + 1160)
    pebble_share = np.where(rocky, ROCKY_PEBBLE_SHARE, PEBBLE_SHARE)
    plants = np.where(dry & (plants == 0) & (pebble_roll < pebble_share), LOOSE_ROCK, plants)
    return plants