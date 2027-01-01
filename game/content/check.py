# Catches typos in the content tables at startup

from game.config.game import GAME
from game.config.simulation import SIM
from game.config.validate import require
from game.content import terrain
from game.content.items import ITEMS
from game.content.plants import PLANTS
from game.content.resources import HARVEST
from game.content.species import SPECIES
from game.content.storms import STORM_TABLES, LIFETIMES
from game.content.cave_species import CAVE_SPECIES

def check_content() -> None:
    grounds = {v.get_name() for v in vars(terrain).values() if isinstance(v, terrain.Terrain)}
    everyone = SPECIES + CAVE_SPECIES
    animals = {s.name for s in everyone}

    for plant in PLANTS[1:]:
        # Glowing plants are scenery, so they don't need one
        require(plant.get_name() in HARVEST or plant.is_scenery(), f"plant '{plant.get_name()}' has no harvest rule")
    for species in SPECIES:
        require(set(species.grounds) <= grounds, f"{species.name} has an unknown ground")
        require(set(species.hunts) <= animals, f"{species.name} hunts an unknown animal")
    require(set(GAME.damage.predators) <= animals, "damage.predators has an unknown animal")
    require(set(GAME.hunger.food_values) <= set(ITEMS), "hunger.food_values has an unknown item")
    require(set(SIM.animals.scraps) <= grounds, "animals.scraps has an unknown ground")
    for kind, levels in STORM_TABLES.items():
        require(sorted(levels) == [1, 2, 3, 4, 5] and len(LIFETIMES.get(kind, [])) == 5, f"{kind} needs levels 1 to 5 and five lifetimes")