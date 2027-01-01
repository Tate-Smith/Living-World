# Every ore. Rarity and richness are set per world in game/config/world.py.

from dataclasses import dataclass
from game.content.plants import COAL_ORE, IRON_ORE, COPPER_ORE, GOLD_ORE
from game.world.geology import COAL, IRON, COPPER, GOLD, SANDSTONE, LIMESTONE, GRANITE, METAMORPHIC, BASALT

@dataclass(frozen=True)
class Ore:
    key: str                 # config names start with this, e.g. coal_share
    ore_id: int              # id in geology.py
    plant: int               # the outcrop you mine
    hosts: tuple[int, ...]   # rock it forms in
    cave_depth: float = 0.0  # meters: shallowest cave it appears in

ORES: tuple[Ore, ...] = (
    Ore("coal", COAL, COAL_ORE, (SANDSTONE,)),
    Ore("iron", IRON, IRON_ORE, (LIMESTONE, SANDSTONE)),
    Ore("copper", COPPER, COPPER_ORE, (BASALT, GRANITE), cave_depth=80),
    Ore("gold", GOLD, GOLD_ORE, (METAMORPHIC, GRANITE), cave_depth=200),
)