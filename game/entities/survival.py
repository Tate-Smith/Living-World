# Numbers for eating, breeding and dying, plus what a dead animal leaves behind.
# Change these to balance the ecosystem.

from game.entities.species import Species
from game.config.simulation import SIM

_a = SIM.animals
HUNGER_SECONDS = _a.hunger_seconds
HUNGRY = _a.hungry
CATCH_DISTANCE = _a.catch_distance
TIRES_AFTER = _a.tires_after
TIRED_SPEED = _a.tired_speed
GROW_UP = _a.grow_up
BREED_WAIT = _a.breed_wait
BREED_DISTANCE = _a.breed_distance
CARCASS_SECONDS = _a.carcass_seconds
REPOPULATE = _a.repopulate_seconds
GRAZE_PLANTS = ("tuft", "flower", "shrub", "reeds")
STARVE_SECONDS = _a.starve_seconds
HUNTER_STARVE_SECONDS = _a.hunter_starve_seconds
FORAGE_EVERY = _a.forage_every
WATER_FOOD_SECONDS = _a.water_food_seconds
SCRAPS = _a.scraps
DEFAULT_SCRAPS = _a.default_scraps
GRAZE_PLANTS = ("tuft", "flower", "shrub", "reeds")

BIG = ("Elephant", "Giraffe", "Cow", "Horse", "Brown bear", "Black bear", "Polar bear",
       "Zebra", "Shark", "Crocodile", "Alligator", "Reindeer", "Deer", "Dolphin")
SMALL = ("Rabbit", "Squirrel", "Meerkat", "Bullfrog", "Salamander", "Small fish",
         "Salmon", "Trout", "Crab", "Chicken", "Arctic hare", "Parrot", "Toucan", "Turtle")

def lifespan_of(name: str) -> float:
    # Seconds
    if name in SMALL:
        return SIM.animals.small_lifespan
    return SIM.animals.big_lifespan if name in BIG else SIM.animals.medium_lifespan

# Awake at night, resting by day
NOCTURNAL = ("Wolf", "Fox", "Arctic fox", "Snowy owl", "Raccoon", "Jaguar", "Lion",
             "Hyena", "Mountain lion", "Alligator", "Crocodile", "Bullfrog", "Salamander")
# Water animals that never rest
ALWAYS_ACTIVE = ("Small fish", "Salmon", "Trout", "Shark", "Octopus", "Dolphin", "Sea turtle", "Crab")

def is_resting(name: str, night: bool):
    if name in ALWAYS_ACTIVE:
        return False
    return night != (name in NOCTURNAL)

def loot(species: Species):
    # [(resource, amount)] you get from the remains
    meat = 6 if species.name in BIG else 1 if species.name in SMALL else 3
    found = [("meat", meat)]
    if species.flies:
        found.append(("feathers", 2))
    elif species.moves == "land":
        found.append(("hide", max(1, meat // 2)))
    return found

class Carcass:
    # What's left of an animal
    def __init__(self, species: Species, variant: int, position):
        self._species, self._variant = species, variant
        self._position = position
        self._age = 0.0

    def get_species(self):
        return self._species

    def get_variant(self):
        return self._variant

    def get_position(self):
        return self._position.copy()

    def update(self, dt: float):
        self._age += dt

    def is_gone(self):
        return self._age >= CARCASS_SECONDS

    def get_state(self):
        return {"species": self._species.name, "variant": self._variant, "age": self._age, "x": self._position.x, "y": self._position.y}

    def set_age(self, age: float):
        self._age = age