# Finds what you can interact with, and picks which one you mean.
# It knows nothing about trees or animals: each "source" describes its own.

from dataclasses import dataclass
from typing import Callable, Protocol
import pygame
from game.core.settings import BLOCK_SIZE
from game.entities.animal import offset_to  # shortest way on the wrapping world
from game.config.game import GAME

REACH: float = GAME.player.reach_tiles * BLOCK_SIZE  # pixels

@dataclass
class Target:
    position: pygame.Vector2     # center of its tile, in world pixels
    label: str                   # shown in the prompt
    action: Callable[[], str]    # does the thing, returns a message
    priority: int = 0            # lower wins when you aren't pointing at anything
    extra_height: int = 0        # lets you point at a treetop, not just the trunk
    repeat: bool = False         # holding the button keeps doing it
    progress: float = 0.0        # 0 to 1, shown as a small bar

    def is_under(self, cursor: pygame.Vector2) -> bool:
        offset = offset_to(self.position, cursor)
        half = BLOCK_SIZE / 2
        return abs(offset.x) <= half and -half - self.extra_height <= offset.y <= half

class TargetSource(Protocol):
    # Anything with this method can offer targets (chests and NPCs later)
    def targets(self, position: pygame.Vector2, reach: float) -> list[Target]: ...

class InteractionSystem:
    def __init__(self, sources: list[TargetSource]) -> None:
        self._sources: list[TargetSource] = sources

    def add_source(self, source: TargetSource) -> None:
        self._sources.append(source)

    def find(self, position: pygame.Vector2, cursor: pygame.Vector2 | None) -> Target | None:
        found: list[Target] = []
        for source in self._sources:
            found += source.targets(position, REACH)
        if not found:
            return None

        # 1. Whatever the mouse is pointing at, if it's in reach
        if cursor is not None:
            pointed = [t for t in found if t.is_under(cursor)]
            if pointed:
                return min(pointed, key=lambda t: offset_to(t.position, cursor).length())

        # 2. Otherwise the most important, then the closest
        return min(found, key=lambda t: (t.priority, offset_to(position, t.position).length()))