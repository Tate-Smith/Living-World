# What the floor of oceans, lakes and rivers is like. To add a floor, add a
# terrain and one FloorType line (plus its tile art).

from dataclasses import dataclass
from game.content.terrain import (Terrain, SEABED_SAND, SEABED_MUD, SEABED_ROCK, SEABED_BASALT,
                                  LAKEBED, RIVER_GRAVEL, SHORE_WALL)
from game.content.plants import BOULDER, LOOSE_ROCK, KELP, SEAGRASS, GLOW_CORAL, SEA_VENT

@dataclass(frozen=True)
class FloorType:
    terrain: Terrain
    kinds: tuple[str, ...]           # "ocean", "lake", "river"
    max_depth: float = float("inf")  # meters
    needs: str | None = None         # "outcrop" or "volcano"
    plants: tuple[tuple[int, float], ...] = ()  # (plant id, share of tiles)

# The first match wins, so keep the catch-all last
FLOORS: tuple[FloorType, ...] = (
    FloorType(SEABED_BASALT, ("ocean",), needs="volcano", plants=((BOULDER, 0.05), (LOOSE_ROCK, 0.03))),
    FloorType(SEABED_ROCK, ("ocean", "lake", "river"), needs="outcrop",
              plants=((BOULDER, 0.14), (LOOSE_ROCK, 0.05), (SEAGRASS, 0.05))),
    FloorType(RIVER_GRAVEL, ("river",), plants=((LOOSE_ROCK, 0.04), (SEAGRASS, 0.08))),
    FloorType(LAKEBED, ("lake",), plants=((SEAGRASS, 0.18), (LOOSE_ROCK, 0.01))),
    FloorType(SEABED_SAND, ("ocean",), max_depth=30, plants=((SEAGRASS, 0.20), (KELP, 0.08), (LOOSE_ROCK, 0.01))),
    FloorType(SEABED_MUD, ("ocean", "lake", "river"), plants=((KELP, 0.01),)),
)

@dataclass(frozen=True)
class DeepLight:
    plant: int
    min_depth: float          # meters
    share: float              # share of empty floor tiles (keep these small)
    needs: str | None = None  # "outcrop" or "volcano"

DEEP_LIGHTS: tuple[DeepLight, ...] = (
    DeepLight(GLOW_CORAL, 150, 0.0012),
    DeepLight(SEA_VENT, 100, 0.003, needs="volcano"),
    DeepLight(SEA_VENT, 300, 0.002, needs="outcrop"),
)

# Everything the underwater layer can draw, including the walls where land is
FLOOR_TERRAINS: list[Terrain] = [floor.terrain for floor in FLOORS] + [SHORE_WALL]