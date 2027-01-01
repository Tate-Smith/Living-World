# Animals that live underground. Same rules as species.py.

from game.content.caves import CAVES
from game.content.species import Species, link_hunters

FLOORS: tuple[str, ...] = tuple(cave.floor.get_name() for cave in CAVES)
ANY_LEVEL: int = -10000  # cave floors are below zero

CAVE_SPECIES: list[Species] = [
    Species("Bat", FLOORS, (3, 7), 45, 190, flies=True, sight=5, weight=1.5, min_level=ANY_LEVEL),
    Species("Glow beetle", FLOORS, (2, 5), 18, 80, sight=4, min_level=ANY_LEVEL),
    Species("Cave spider", FLOORS, (1, 2), 35, 200, hunts=("Glow beetle",), shy=False, weight=0.6,
            min_level=ANY_LEVEL),
    Species("Blind cavefish", ("cave water",), (3, 6), 25, 110, moves="water", shy=False, weight=3,
            min_level=ANY_LEVEL),
]
link_hunters(CAVE_SPECIES)