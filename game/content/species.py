# Every animal kind is one entry in SPECIES. To add one, add a line (and its art).

# ---------- Habitats: which ground names an animal can spawn on ----------
FOREST = ("forest floor",)
OPEN = ("grass", "forest floor")            # woodland and meadow
BOREAL = ("forest floor", "taiga")
ARCTIC = ("tundra", "snow", "ice")
MOUNTAIN = ("rock", "snow", "grass", "taiga", "tundra", "forest floor")
JUNGLE = ("rainforest floor",)
SAVANNA = ("savanna",)
DESERT = ("desert",)
SWAMP = ("wetland",)
FRESH = ("river", "lake")
SEA = ("water", "deep water")
BEACH = ("sand",)
FARM = ("grass",)  # stand-in until the game has real farms

class Species:
    def __init__(self, name: str, grounds: tuple, herd: tuple, walk: float, run: float, moves: str = "land", flies: bool = False, hunts: tuple = (),
                 shy: bool = True, sight: float = 7, weight: float = 1.0, min_level: int = 0, max_level: int = 999):
        self.name = name          # must match the art file names
        self.grounds = grounds    # habitat
        self.herd = herd          # (smallest, largest) group
        self.walk = walk          # pixels per second
        self.run = run            # (you move at 300)
        self.moves = moves        # "land", "water" or "both"
        self.flies = flies
        self.hunts = hunts        # names it chases
        self.shy = shy            # runs from you
        self.sight = sight        # tiles
        self.weight = weight      # how common compared to others in the same place
        self.min_level = min_level  # height range (1 level = 50 m)
        self.max_level = max_level
        self.flees: tuple = ()    # filled in below

S = Species
SPECIES = [
    # Forests and grasslands
    S("Deer", OPEN + ("taiga",), (2, 5), 45, 230, weight=2),
    S("Rabbit", OPEN, (2, 4), 40, 210, weight=2),
    S("Fox", OPEN, (1, 2), 55, 220, hunts=("Rabbit", "Squirrel", "Chicken")),
    S("Wolf", BOREAL + ("grass",), (2, 4), 50, 215, hunts=("Deer", "Wild boar", "Reindeer", "Sheep"), shy=False, sight=10, weight=0.5),
    S("Wild boar", FOREST, (2, 4), 40, 190),
    S("Squirrel", BOREAL, (1, 3), 50, 200),
    S("Raccoon", FOREST, (1, 2), 35, 150),
    S("Brown bear", BOREAL, (1, 1), 35, 190, shy=False, weight=0.4),
    S("Black bear", FOREST, (1, 1), 35, 180, shy=False, weight=0.4),
    # Tundra and snow (not the high peaks)
    S("Polar bear", ARCTIC, (1, 1), 35, 190, hunts=("Reindeer",), shy=False, weight=0.4, max_level=14),
    S("Arctic fox", ARCTIC, (1, 2), 55, 220, hunts=("Arctic hare",), max_level=14),
    S("Snowy owl", ARCTIC, (1, 1), 30, 200, flies=True, hunts=("Arctic hare",), max_level=14),
    S("Arctic hare", ARCTIC, (2, 4), 40, 230, max_level=14),
    S("Reindeer", ARCTIC + ("taiga",), (3, 7), 45, 220, max_level=14),
    # Mountains
    S("Marmot", MOUNTAIN, (2, 4), 35, 160, min_level=10, weight=3),
    S("Mountain goat", MOUNTAIN, (2, 5), 40, 190, min_level=10, weight=3),
    S("Bighorn sheep", MOUNTAIN, (2, 5), 40, 190, min_level=10, weight=3),
    S("Mountain lion", MOUNTAIN, (1, 1), 50, 240, hunts=("Mountain goat", "Bighorn sheep", "Marmot"), shy=False, min_level=10),
    S("Eagle", MOUNTAIN, (1, 1), 35, 250, flies=True, hunts=("Marmot",), min_level=10, weight=2),
    # Jungle
    S("Monkey", JUNGLE, (3, 6), 45, 180),
    S("Jaguar", JUNGLE, (1, 1), 45, 240, hunts=("Tapir", "Monkey", "Sloth"), shy=False, weight=0.4),
    S("Sloth", JUNGLE, (1, 1), 8, 20, shy=False),
    S("Toucan", JUNGLE, (1, 3), 25, 180, flies=True),
    S("Tapir", JUNGLE, (1, 2), 35, 170),
    S("Snake", JUNGLE + SWAMP + DESERT, (1, 1), 20, 80, shy=False),
    S("Parrot", JUNGLE, (2, 5), 25, 190, flies=True),
    # Savanna
    S("Zebra", SAVANNA, (4, 8), 50, 250, weight=2),
    S("Elephant", SAVANNA, (2, 5), 35, 140, shy=False),
    S("Giraffe", SAVANNA, (2, 4), 40, 200),
    S("Lion", SAVANNA, (2, 4), 40, 230, hunts=("Zebra", "Giraffe", "Ostrich"), shy=False, weight=0.5),
    S("Meerkat", SAVANNA, (3, 6), 35, 170),
    S("Hyena", SAVANNA, (2, 4), 50, 220, hunts=("Zebra", "Meerkat"), shy=False, weight=0.6),
    S("Ostrich", SAVANNA, (1, 3), 55, 280),
    # Swamps and wetlands
    S("Bullfrog", SWAMP, (2, 4), 20, 110, moves="both"),
    S("Alligator", SWAMP, (1, 2), 20, 120, moves="both", hunts=("Duck", "Heron"), shy=False, weight=0.6),
    S("Crocodile", SWAMP + FRESH, (1, 2), 20, 120, moves="both", hunts=("Duck",), shy=False, weight=0.3, max_level=6),
    S("Turtle", SWAMP, (1, 3), 10, 30, moves="both"),
    S("Heron", SWAMP, (1, 2), 25, 180, flies=True),
    S("Salamander", SWAMP, (1, 3), 15, 70, moves="both"),
    # Water
    S("Small fish", FRESH + SEA, (4, 8), 30, 120, moves="water", shy=False, weight=3),
    S("Salmon", FRESH, (3, 6), 40, 170, moves="water"),
    S("Trout", FRESH, (2, 5), 40, 160, moves="water"),
    S("Shark", SEA, (1, 1), 50, 210, moves="water", hunts=("Small fish", "Sea turtle"), shy=False, weight=0.4),
    S("Octopus", SEA, (1, 1), 20, 150, moves="water"),
    S("Sea turtle", SEA, (1, 2), 25, 90, moves="both", shy=False),
    S("Dolphin", SEA, (2, 5), 70, 260, moves="water", shy=False),
    S("Crab", BEACH, (2, 4), 20, 90, moves="both", max_level=1),
    # Farm animals (rare on grassland for now)
    S("Chicken", FARM, (3, 6), 30, 150, weight=0.15),
    S("Cow", FARM, (2, 5), 25, 130, shy=False, weight=0.15),
    S("Sheep", FARM, (3, 6), 30, 150, weight=0.15),
    S("Goat", FARM, (2, 4), 35, 170, weight=0.15),
    S("Horse", ("grass", "savanna"), (3, 6), 55, 270, weight=0.6),
    S("Pig", FARM, (2, 4), 25, 120, shy=False, weight=0.15),
    S("Duck", FARM + SWAMP + FRESH, (2, 5), 30, 190, moves="both", flies=True, weight=0.6),
]

def link_hunters(species_list: list[Species]) -> None:
    # An animal runs from whatever hunts it, plus from you if it's shy
    for species in species_list:
        hunters = tuple(other.name for other in species_list if species.name in other.hunts)
        species.flees = hunters + (("Player",) if species.shy else ())

link_hunters(SPECIES)