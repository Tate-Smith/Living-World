# Gathering things and keeping what you gathered.
#   Harvester  offers plants and rocks as targets
#   Scavenger  offers animal remains as targets

import pygame
from game.core.settings import BLOCK_SIZE, WORLD_WIDTH, WORLD_HEIGHT
from game.world.world import World
from game.world.plants import PLANTS
from game.entities.animal import offset_to
from game.entities.animal_manager import AnimalManager
from game.entities.survival import Carcass, loot
from game.player.interaction import Target
from game.items.inventory import Inventory
from game.items.registry import display_name
from game.items.dropped import DroppedItems
from game.world.resources import HARVEST, VERBS, hits_needed, roll_drops
from game.render.effects import HarvestEffects
import random

SOLID_PLANTS = {plant.get_name() for plant in PLANTS[1:] if plant.is_solid()}
TALL_PLANTS = SOLID_PLANTS - {"boulder", "coal ore", "iron ore", "copper ore", "gold ore"}

class Harvester:
    def __init__(self, inventory: Inventory, world: World, drops: DroppedItems, effects: HarvestEffects) -> None:
        self._inventory: Inventory = inventory
        self._world: World = world
        self._drops: DroppedItems = drops
        self._effects: HarvestEffects = effects

    def targets(self, position: pygame.Vector2, reach: float) -> list[Target]:
        here_x, here_y = int(position.x // BLOCK_SIZE), int(position.y // BLOCK_SIZE)
        span = int(reach // BLOCK_SIZE) + 1
        found: list[Target] = []
        for x in range(here_x - span, here_x + span + 1):
            for y in range(here_y - span, here_y + span + 1):
                name = self._world.get_plant_name(x, y)
                center = pygame.Vector2(x + 0.5, y + 0.5) * BLOCK_SIZE
                if not name or position.distance_to(center) > reach:
                    continue
                spot = (x % WORLD_WIDTH, y % WORLD_HEIGHT)
                label = f"{VERBS.get(name, 'Harvest')} {name}"
                hits = self._hits_on(spot, name)
                if hits:
                    label += f" ({hits}/{hits_needed(name)})"
                found.append(Target(center, label, lambda spot=spot, name=name: self._hit(spot, name),
                                    priority=1, extra_height=BLOCK_SIZE if name in TALL_PLANTS else 0,
                                    repeat=True, progress=hits / hits_needed(name)))
        return found

    def _hits_on(self, spot: tuple[int, int], name: str) -> int:
        return self._world.get_hits(*spot)

    def _hit(self, spot: tuple[int, int], name: str) -> str:
        hits = self._world.hit_plant(*spot)
        self._effects.hit(spot, name)
        if hits < hits_needed(name):
            return f"Working on {name} {hits}/{hits_needed(name)}"
        return self._finish(spot, name)

    def _finish(self, spot: tuple[int, int], name: str) -> str:
        # Enough hits: remove the plant and hand out the reward
        self._world.harvest(*spot)
        center = pygame.Vector2(spot[0] + 0.5, spot[1] + 0.5) * BLOCK_SIZE
        pops = HARVEST[name].pops
        messages: list[str] = []
        for item_id, amount in roll_drops(name):
            if pops:  # scatter around the tile, hopping out from its middle
                scatter = pygame.Vector2(random.uniform(-14, 14), random.uniform(-6, 14))
                self._drops.drop(item_id, amount, center + scatter, center)
                messages.append(f"{amount} {display_name(item_id)} dropped")
            else:
                left = self._inventory.add(item_id, amount)
                if left:
                    self._drops.drop(item_id, left, center)
                messages.append(f"+{amount} {display_name(item_id)}")
        return ", ".join(messages)

class Scavenger:
    def __init__(self, animals: AnimalManager, inventory: Inventory, drops: DroppedItems) -> None:   # Scavenger
        self._animals: AnimalManager = animals
        self._inventory: Inventory = inventory
        self._drops: DroppedItems = drops

    def targets(self, position: pygame.Vector2, reach: float) -> list[Target]:
        found: list[Target] = []
        for carcass in self._animals.get_carcasses():
            if offset_to(position, carcass.get_position()).length() > reach:
                continue
            name = carcass.get_species().name.lower()
            found.append(Target(carcass.get_position(), f"Collect {name} remains", lambda carcass=carcass: self._collect(carcass)))
        return found

    def _collect(self, carcass: Carcass) -> str:
        found = self._animals.take_carcass(carcass)
        for resource, amount in found:
            left = self._inventory.add(resource, amount)
            if left:
                self._drops.drop(resource, left, carcass.get_position())
        return ", ".join(f"+{amount} {display_name(resource)}" for resource, amount in found) or "Nothing left"