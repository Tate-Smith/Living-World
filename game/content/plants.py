# Every plant and rock that can sit on a tile

class Plant:
    def __init__(self, name: str, solid: bool = False, mineral: bool = False) -> None:
        self._name = name        # also the image file name
        self._solid = solid      # True = you can't walk through it
        self._mineral = mineral  # rock: never burns, storm-breaks or regrows

    def is_mineral(self) -> bool:
        return self._mineral

    def get_name(self) -> str:
        return self._name

    def is_solid(self) -> bool:
        return self._solid

# Position in this list is the plant id, and saves store it: only add to the END.
# 0 means nothing.
PLANTS: list[Plant | None] = [
    None,
    Plant("oak", True), Plant("pine", True), Plant("jungle tree", True), Plant("cactus", True),
    Plant("shrub"), Plant("tuft"), Plant("reeds"), Plant("flower"),
    Plant("boulder", True, True), Plant("coal ore", True, True), Plant("iron ore", True, True),
    Plant("copper ore", True, True), Plant("gold ore", True, True), Plant("loose rock", False, True),
]
OAK, PINE, JUNGLE, CACTUS, SHRUB, TUFT, REEDS, FLOWER = range(1, 9)
BOULDER, COAL_ORE, IRON_ORE, COPPER_ORE, GOLD_ORE, LOOSE_ROCK = range(9, 15)