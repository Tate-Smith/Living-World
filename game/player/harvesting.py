# Gathering plants and keeping what you gathered.
# Two classes with separate jobs:
#   Inventory  only stores amounts
#   Harvester  decides what you hit and what you get

import pygame
from game.core.settings import BLOCK_SIZE
from game.world.world import World
from game.world.resources import HARVEST

REACH = 1.6  # how far you can harvest, in tiles

class Inventory:
    def __init__(self):
        self._items: dict = {}  # resource name -> amount

    def add(self, name: str, amount: int):
        # .get(name, 0) means "0 if you don't have any yet"
        self._items[name] = self._items.get(name, 0) + amount

    def get_state(self):
        return dict(self._items)

    def load_state(self, state: dict):
        self._items = dict(state)

    def describe(self):
        # One line of text for the screen
        if not self._items:
            return "Inventory: empty"
        return "Inventory: " + ", ".join(f"{name} {amount}" for name, amount in self._items.items())

class Harvester:
    def __init__(self, inventory: Inventory):
        self._inventory = inventory
        self._hits: dict = {}  # tile -> hits so far, for half-chopped trees

    def _nearest_plant(self, pos: pygame.Vector2, world: World):
        # Returns ((x, y), plant name) for the closest plant in reach, or None
        here = pos / BLOCK_SIZE  # pixels -> tiles
        best, best_distance = None, REACH

        # Only the 5 x 5 tiles around you can possibly be in reach
        for x in range(int(here.x) - 2, int(here.x) + 3):
            for y in range(int(here.y) - 2, int(here.y) + 3):
                name = world.get_plant_name(x, y)
                distance = here.distance_to((x + 0.5, y + 0.5))  # to the tile's center
                if name and distance <= best_distance:
                    best, best_distance = ((x, y), name), distance
        return best

    def use(self, pos: pygame.Vector2, world: World):
        # One hit on the nearest plant. Returns a message for the screen.
        found = self._nearest_plant(pos, world)
        if found is None:
            return "Nothing to harvest"

        spot, name = found
        needed, resource, amount = HARVEST[name]

        # Take the old hit count out, and add this hit
        hits = self._hits.pop(spot, 0) + 1
        if hits < needed:
            self._hits[spot] = hits  # not done yet, so remember it
            return f"Working on {name} {hits}/{needed}"

        # Enough hits: remove the plant and collect the reward
        world.harvest(*spot)
        self._inventory.add(resource, amount)
        return f"+{amount} {resource}"