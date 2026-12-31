# Gathering things and keeping what you gathered.
#   Harvester  offers plants and rocks as targets
#   Scavenger  offers animal remains as targets

import random
import pygame
from game.core.settings import BLOCK_SIZE, WORLD_WIDTH, WORLD_HEIGHT
from game.world.world import World
from game.world.plants import PLANTS
from game.entities.animal import offset_to
from game.entities.animal_manager import AnimalManager
from game.entities.survival import Carcass
from game.player.interaction import Target
from game.items.inventory import Inventory
from game.content.items import display_name
from game.items.dropped import DroppedItems
from game.content.tools import ToolStats, tool_stats
from game.content.resources import HARVEST, VERBS, roll_drops
from game.render.effects import HarvestEffects

SOLID_PLANTS = {plant.get_name() for plant in PLANTS[1:] if plant.is_solid()}
TALL_PLANTS = SOLID_PLANTS - {"boulder", "coal ore", "iron ore", "copper ore", "gold ore"}

class Harvester:
    def __init__(self, inventory: Inventory, world: World, drops: DroppedItems, effects: HarvestEffects) -> None:
        self._inventory: Inventory = inventory
        self._world: World = world
        self._drops: DroppedItems = drops
        self._effects: HarvestEffects = effects

    def _matching_tool(self, name: str) -> ToolStats | None:
        # The held tool's numbers, but only if it's the right kind for this
        stack = self._inventory.get_selected()
        stats = tool_stats(stack.item_id) if stack else None
        return stats if stats and stats.kind == HARVEST[name].tool else None

    def targets(self, position: pygame.Vector2, reach: float) -> list[Target]:
        here_x, here_y = int(position.x // BLOCK_SIZE), int(position.y // BLOCK_SIZE)
        span = int(reach // BLOCK_SIZE) + 1
        found: list[Target] = []
        for x in range(here_x - span, here_x + span + 1):
            for y in range(here_y - span, here_y + span + 1):
                name = self._world.get_plant_name(x, y)
                center = pygame.Vector2(x + 0.5, y + 0.5) * BLOCK_SIZE
                if name not in HARVEST or position.distance_to(center) > reach:
                    continue
                spot = (x % WORLD_WIDTH, y % WORLD_HEIGHT)
                rule = HARVEST[name]
                blocked = rule.required and self._matching_tool(name) is None
                label = f"{VERBS.get(name, 'Harvest')} {name}"
                hits = self._world.get_hits(*spot)
                if blocked:
                    label += f" (needs {rule.tool})"
                elif hits:
                    label += f" ({hits}/{rule.hits})"
                found.append(Target(center, label, lambda spot=spot, name=name: self._hit(spot, name),
                                    priority=1, extra_height=BLOCK_SIZE if name in TALL_PLANTS else 0,
                                    repeat=not blocked, progress=hits / rule.hits))
        return found

    def _hit(self, spot: tuple[int, int], name: str) -> str:
        rule = HARVEST[name]
        tool = self._matching_tool(name)
        if rule.required and tool is None:
            return f"You need a {rule.tool} for {name}"
        hits = 0
        # hit_plant adds one point, so a stronger tool calls it several times
        for _ in range(tool.power if tool else 1):
            hits = self._world.hit_plant(*spot)
            if hits >= rule.hits:
                break
        self._effects.hit(spot, name)
        if hits >= rule.hits:
            message = self._finish(spot, name)
        else:
            message = f"Working on {name} {hits}/{rule.hits}"
        if tool:  # only the right tool wears down
            broke = self._inventory.wear_selected()
            if broke:
                message += f". {broke}"
        return message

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
    def __init__(self, animals: AnimalManager, inventory: Inventory, drops: DroppedItems) -> None:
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