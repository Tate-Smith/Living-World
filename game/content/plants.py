# Every plant and rock that can sit on a tile

class Plant:
    def __init__(self, name: str, solid: bool = False, mineral: bool = False,
                 light: tuple[int, int, int] | None = None, light_tiles: float = 0.0) -> None:
        self._light = light              # color it glows, or None
        self._light_tiles = light_tiles  # how far the glow reaches
        self._name = name        # also the image file name
        self._solid = solid      # True = you can't walk through it
        self._mineral = mineral  # rock: never burns, storm-breaks or regrows

    def is_mineral(self) -> bool:
        return self._mineral

    def get_name(self) -> str:
        return self._name

    def is_solid(self) -> bool:
        return self._solid

    def get_light(self) -> tuple[int, int, int] | None:
        return self._light

    def get_light_tiles(self) -> float:
        return self._light_tiles

# Position in this list is the plant id, and saves store it: only add to the END.
# 0 means nothing.
PLANTS: list[Plant | None] = [
    None,
    Plant("oak", True), Plant("pine", True), Plant("jungle tree", True), Plant("cactus", True),
    Plant("shrub"), Plant("tuft"), Plant("reeds"), Plant("flower"),
    Plant("boulder", True, True), Plant("coal ore", True, True), Plant("iron ore", True, True),
    Plant("copper ore", True, True), Plant("gold ore", True, True), Plant("loose rock", False, True),
    Plant("kelp"), Plant("seagrass"),
    Plant("glow coral", light=(70, 225, 200), light_tiles=3.5),
    Plant("sea vent", True, True, light=(255, 135, 55), light_tiles=4.5),
]
OAK, PINE, JUNGLE, CACTUS, SHRUB, TUFT, REEDS, FLOWER = range(1, 9)
BOULDER, COAL_ORE, IRON_ORE, COPPER_ORE, GOLD_ORE, LOOSE_ROCK = range(9, 15)
KELP, SEAGRASS, GLOW_CORAL, SEA_VENT = range(15, 19)