# Numbers for eating, breeding and dying, plus what a dead animal leaves behind.
# Change these to balance the ecosystem.

from game.entities.species import Species

HUNGER_SECONDS = 240   # time to go from full to starving
HUNGRY = 0.5           # above this, predators hunt and grazers eat
CATCH_DISTANCE = 22    # pixels
TIRES_AFTER = 4        # seconds of fleeing before an animal slows down
TIRED_SPEED = 0.65     # share of normal speed when tired
GROW_UP = 300          # seconds until a baby is an adult
BREED_WAIT = 600       # seconds between babies
BREED_DISTANCE = 64    # how close two parents must be, in pixels
CARCASS_SECONDS = 1200 # remains last 20 minutes unless collected
REPOPULATE = 1200      # seconds before an emptied area gets new animals
GRAZE_PLANTS = ("tuft", "flower", "shrub", "reeds")
STARVE_SECONDS = 600          # how long a grazer lasts once completely starving
HUNTER_STARVE_SECONDS = 1800  # hunters last longer between catches
FORAGE_EVERY = 1.0            # seconds between searches for a plant
WATER_FOOD_SECONDS = 60       # feeding in water (weed, plankton, insects)
# Share of hunger offset by scraps when no plant is near. Below 1 = slowly starving.
SCRAPS = {"sand": 1.5, "desert": 1.1, "snow": 0.9, "ice": 0.9, "rock": 0.9}
DEFAULT_SCRAPS = 0.5

BIG = ("Elephant", "Giraffe", "Cow", "Horse", "Brown bear", "Black bear", "Polar bear",
       "Zebra", "Shark", "Crocodile", "Alligator", "Reindeer", "Deer", "Dolphin")
SMALL = ("Rabbit", "Squirrel", "Meerkat", "Bullfrog", "Salamander", "Small fish",
         "Salmon", "Trout", "Crab", "Chicken", "Arctic hare", "Parrot", "Toucan", "Turtle")

def lifespan_of(name: str) -> float:
    # Seconds. One game year is 120000.
    if name in SMALL:
        return 60000
    return 360000 if name in BIG else 180000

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