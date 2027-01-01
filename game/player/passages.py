# Cave entrances and exits, offered as things you can press E on

from typing import Callable
import pygame
from game.core.settings import BLOCK_SIZE
from game.player.interaction import Target
from game.player.player import Player
from game.world.layers import SURFACE, CAVES
from game.world.world import World

# plant name -> (layer it leads to, prompt, message)
PASSAGES: dict[str, tuple[str, str, str]] = {
    "cave entrance": (CAVES, "Enter cave", "You climb down into the dark"),
    "cave exit": (SURFACE, "Climb out", "You climb back to the surface"),
    "cave entrance small": (CAVES, "Enter cave", "You squeeze down into the dark"),
    "cave entrance large": (CAVES, "Enter cave", "You walk down into the dark"),
}

class Passages:
    def __init__(self, world: World, player: Player, switch_layer: Callable[[str], None]) -> None:
        self._world: World = world
        self._player: Player = player
        self._switch: Callable[[str], None] = switch_layer

    def targets(self, position: pygame.Vector2, reach: float) -> list[Target]:
        here_x, here_y = int(position.x // BLOCK_SIZE), int(position.y // BLOCK_SIZE)
        span = int(reach // BLOCK_SIZE) + 1
        found: list[Target] = []
        for x in range(here_x - span, here_x + span + 1):
            for y in range(here_y - span, here_y + span + 1):
                passage = PASSAGES.get(self._world.get_plant_name(x, y))
                center = pygame.Vector2(x + 0.5, y + 0.5) * BLOCK_SIZE
                if passage is None or position.distance_to(center) > reach:
                    continue
                layer, label, message = passage
                found.append(Target(center, label, lambda center=center, layer=layer, message=message:
                                    self._travel(center, layer, message), priority=0))
        return found

    def _travel(self, center: pygame.Vector2, layer: str, message: str) -> str:
        self._switch(layer)
        self._player.set_position(center.x, center.y)  # the matching tile on the other side
        return message