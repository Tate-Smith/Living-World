# Kinds of cave. Depth and rock decide which one you're in. To add a cave, add
# two terrains, one CaveType line and the tile art.

from dataclasses import dataclass
from game.content.terrain import (Terrain, MOSS_FLOOR, MOSS_WALL, CAVE_FLOOR, CAVE_WALL, GRANITE_FLOOR,
                                  GRANITE_WALL, BASALT_FLOOR, BASALT_WALL, DEEP_FLOOR, DEEP_WALL,
                                  CAVE_WATER, CAVE_LAVA, CAVE_PIT)
from game.content.plants import BOULDER, LOOSE_ROCK, GLOW_MUSHROOM
from game.world.geology import SANDSTONE, LIMESTONE, GRANITE, METAMORPHIC, BASALT

ANY_ROCK: tuple[int, ...] = (SANDSTONE, LIMESTONE, GRANITE, METAMORPHIC, BASALT)

@dataclass(frozen=True)
class CaveType:
    floor: Terrain
    wall: Terrain
    plants: tuple[tuple[int, float], ...]   # (plant id, share of open tiles)
    rocks: tuple[int, ...] = ANY_ROCK
    min_depth: float = -1e9                 # meters below ground
    max_depth: float = 1e9

# The first match wins
CAVES: tuple[CaveType, ...] = (
    CaveType(MOSS_FLOOR, MOSS_WALL, ((GLOW_MUSHROOM, 0.025), (LOOSE_ROCK, 0.02)), max_depth=90),
    CaveType(DEEP_FLOOR, DEEP_WALL, ((GLOW_MUSHROOM, 0.002), (BOULDER, 0.03)), min_depth=350),
    CaveType(CAVE_FLOOR, CAVE_WALL, ((GLOW_MUSHROOM, 0.012), (LOOSE_ROCK, 0.02)), (SANDSTONE, LIMESTONE)),
    CaveType(GRANITE_FLOOR, GRANITE_WALL, ((GLOW_MUSHROOM, 0.004), (LOOSE_ROCK, 0.03), (BOULDER, 0.015)),
             (GRANITE, METAMORPHIC)),
    CaveType(BASALT_FLOOR, BASALT_WALL, ((GLOW_MUSHROOM, 0.003), (LOOSE_ROCK, 0.02), (BOULDER, 0.02)), (BASALT,)),
)
CAVE_TERRAINS: list[Terrain] = [t for cave in CAVES for t in (cave.floor, cave.wall)] + [CAVE_WATER, CAVE_LAVA, CAVE_PIT]
FLOOR_FOR_WALL: dict[str, Terrain] = {cave.wall.get_name(): cave.floor for cave in CAVES}