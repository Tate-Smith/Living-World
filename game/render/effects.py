# Visual feedback for harvesting: shaking and flying chips. Never changes the world.

import math
import random
import pygame
from game.core.settings import BLOCK_SIZE, WORLD_WIDTH, WORLD_HEIGHT
from game.core.camera import Camera
from game.entities.animal import offset_to

SHAKE_SECONDS = 0.2
CHIP_SECONDS = 0.35
GRAVITY = 420  # pixels per second, per second
WOOD_CHIP = (165, 115, 70)
STONE_CHIP = (165, 162, 155)
LEAF_CHIP = (110, 170, 80)
CHIP_COLORS = {"oak": WOOD_CHIP, "pine": WOOD_CHIP, "jungle tree": WOOD_CHIP,
               "boulder": STONE_CHIP, "coal ore": (70, 70, 75), "iron ore": (190, 110, 70),
               "copper ore": (80, 170, 130), "gold ore": (245, 200, 60), "loose rock": STONE_CHIP}

class Chip:
    def __init__(self, position: pygame.Vector2, velocity: pygame.Vector2, color: tuple) -> None:
        self.position: pygame.Vector2 = position
        self.velocity: pygame.Vector2 = velocity
        self.color: tuple = color
        self.life: float = CHIP_SECONDS

class HarvestEffects:
    def __init__(self) -> None:
        self._shakes: dict[tuple[int, int], float] = {}  # tile -> seconds left
        self._chips: list[Chip] = []

    def hit(self, spot: tuple[int, int], plant: str) -> None:
        self._shakes[spot] = SHAKE_SECONDS
        center = pygame.Vector2(spot[0] + 0.5, spot[1] + 0.5) * BLOCK_SIZE
        color = CHIP_COLORS.get(plant, LEAF_CHIP)
        for _ in range(5):
            velocity = pygame.Vector2(random.uniform(-70, 70), random.uniform(-130, -50))
            self._chips.append(Chip(center.copy(), velocity, color))

    def update(self, dt: float) -> None:
        self._shakes = {spot: left - dt for spot, left in self._shakes.items() if left > dt}
        for chip in self._chips:
            chip.velocity.y += GRAVITY * dt
            chip.position += chip.velocity * dt
            chip.life -= dt
        self._chips = [chip for chip in self._chips if chip.life > 0]

    def shake_offset(self, x: int, y: int) -> int:
        # Sideways pixels to nudge the plant on this tile
        spot = (x % WORLD_WIDTH, y % WORLD_HEIGHT)
        if spot not in self._shakes:
            return 0
        return round(math.sin(self._shakes[spot] * 60) * 2)

    def draw(self, screen: pygame.Surface, camera: Camera) -> None:
        middle = pygame.Vector2(screen.get_rect().center)
        center = camera.get_offset() + middle
        for chip in self._chips:
            place = middle + offset_to(center, chip.position)
            screen.fill(chip.color, (round(place.x), round(place.y), 3, 3))