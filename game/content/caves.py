# Kinds of cave. The rock under a tile decides which one you're in. To add a
# cave, add two terrains, one CaveType line and the tile art.

from dataclasses import dataclass
from game.content.terrain import (Terrain, CAVE_FLOOR, CAVE_WALL, GRANITE_FLOOR, GRANITE_WALL, BASALT_FLOOR, BASALT_WALL)
from game.content.plants import BOULDER, LOOSE_ROCK, GLOW_MUSHROOM
from game.world.geology import SANDSTONE, LIMESTONE, GRANITE, METAMORPHIC, BASALT

@dataclass(frozen=True)
class CaveType:
    floor: Terrain
    wall: Terrain
    rocks: tuple[int, ...]                  # rock ids it forms in
    plants: tuple[tuple[int, float], ...]   # (plant id, share of open tiles)

CAVES: tuple[CaveType, ...] = (
    CaveType(CAVE_FLOOR, CAVE_WALL, (SANDSTONE, LIMESTONE), ((GLOW_MUSHROOM, 0.012), (LOOSE_ROCK, 0.02))),
    CaveType(GRANITE_FLOOR, GRANITE_WALL, (GRANITE, METAMORPHIC), ((GLOW_MUSHROOM, 0.004), (LOOSE_ROCK, 0.03), (BOULDER, 0.015))),
    CaveType(BASALT_FLOOR, BASALT_WALL, (BASALT,), ((GLOW_MUSHROOM, 0.003), (LOOSE_ROCK, 0.02), (BOULDER, 0.02))),
)
CAVE_TERRAINS: list[Terrain] = [t for cave in CAVES for t in (cave.floor, cave.wall)]