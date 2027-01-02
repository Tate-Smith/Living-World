# Every plant and rock that can sit on a tile

class Plant:
    def __init__(self, name: str, solid: bool = False, mineral: bool = False,
                 light: tuple[int, int, int] | None = None, light_tiles: float = 0.0, scenery: bool = False,
                 ground_art: bool = False) -> None:
        self._light = light              # color it glows, or None
        self._light_tiles = light_tiles  # how far the glow reaches
        self._name = name        # also the image file name
        self._solid = solid      # True = you can't walk through it
        self._mineral = mineral  # rock: never burns, storm-breaks or regrows
        self._scenery = scenery          # part of the world: can't be harvested
        self._ground_art = ground_art    # always drawn under you, however big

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

    def is_scenery(self) -> bool:
        return self._scenery

    def is_ground_art(self) -> bool:
        return self._ground_art

# Position in this list is the plant id, and saves store it: only add to the END.
# 0 means nothing.
PLANTS: list[Plant | None] = [
    None,
    Plant("oak", True), Plant("pine", True), Plant("jungle tree", True), Plant("cactus", True),
    Plant("shrub"), Plant("tuft"), Plant("reeds"), Plant("flower"),
    Plant("boulder", True, True), Plant("coal ore", True, True), Plant("iron ore", True, True),
    Plant("copper ore", True, True), Plant("gold ore", True, True), Plant("loose rock", False, True),
    Plant("kelp"), Plant("seagrass"),
    Plant("glow coral", light=(70, 225, 200), light_tiles=3.5, scenery=True),
    Plant("sea vent", True, True, light=(255, 135, 55), light_tiles=4.5, scenery=True),
    Plant("cave entrance", mineral=True, scenery=True, ground_art=True),
    Plant("cave exit", mineral=True, light=(215, 220, 230), light_tiles=4.5, scenery=True),
    Plant("glow mushroom", light=(120, 235, 140), light_tiles=2.5, scenery=True),
    Plant("cave entrance small", mineral=True, scenery=True, ground_art=True),
    Plant("cave entrance large", mineral=True, scenery=True, ground_art=True),
    Plant("standing stones", True, True, scenery=True), Plant("ancient tree", True, True, scenery=True),
    Plant("bone field", mineral=True, scenery=True, ground_art=True),
    Plant("crystal spire", True, True, light=(120, 220, 255), light_tiles=3.0, scenery=True),
    Plant("crystal cluster", True, True, light=(200, 140, 255), light_tiles=4.5, scenery=True),
]
OAK, PINE, JUNGLE, CACTUS, SHRUB, TUFT, REEDS, FLOWER = range(1, 9)
BOULDER, COAL_ORE, IRON_ORE, COPPER_ORE, GOLD_ORE, LOOSE_ROCK = range(9, 15)
KELP, SEAGRASS, GLOW_CORAL, SEA_VENT = range(15, 19)
CAVE_ENTRANCE, CAVE_EXIT, GLOW_MUSHROOM = range(19, 22)
ENTRANCE_SMALL, ENTRANCE_LARGE = range(22, 24)
STANDING_STONES, ANCIENT_TREE, BONE_FIELD, CRYSTAL_SPIRE, CRYSTAL_CLUSTER = range(24, 29)