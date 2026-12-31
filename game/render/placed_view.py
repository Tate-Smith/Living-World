# Draws placed objects, and the light campfires give at night

import os
import pygame
from game.core.settings import BLOCK_SIZE
from game.core.camera import Camera
from game.entities.animal import offset_to
from game.render.tileset import PLANT_FOLDER, PLANT_SCALE
from game.world.placed import PlacedObject
from game.config.game import GAME
from game.render.lighting import LightMask

LIGHT_RADIUS = int(GAME.items.campfire_light_tiles * BLOCK_SIZE)
FLAME_MS = 200

def _load(name: str) -> pygame.Surface:
    art = pygame.image.load(os.path.join(PLANT_FOLDER, f"{name}.png")).convert_alpha()
    return pygame.transform.scale_by(art, PLANT_SCALE)

class PlacedView:
    def __init__(self) -> None:
        self._art: dict[str, list[pygame.Surface]] = {
            "campfire": [_load("campfire_0"), _load("campfire_1")],
            "chest": [_load("chest")],
            "torch": [_load("torch_0"), _load("torch_1")],
        }
        self._mask: LightMask = LightMask()

    def _place(self, screen: pygame.Surface, camera: Camera, item: PlacedObject) -> pygame.Vector2:
        middle = pygame.Vector2(screen.get_rect().center)
        return middle + offset_to(camera.get_offset() + middle, item.center())

    def get_drawables(self, screen: pygame.Surface, camera: Camera,
                      items: list[PlacedObject]) -> list[tuple[int, pygame.Surface, pygame.Rect]]:
        # Same shape that plants and animals use
        frame = pygame.time.get_ticks() // FLAME_MS
        view = screen.get_rect()
        found: list[tuple[int, pygame.Surface, pygame.Rect]] = []
        for item in items:
            frames = self._art[item.kind]
            image = frames[frame % len(frames)]
            place = self._place(screen, camera, item)
            rect = image.get_rect(center=(int(place.x), int(place.y)))
            if rect.colliderect(view):
                found.append((rect.bottom, image, rect))
        return found

    def lights(self, screen: pygame.Surface, camera: Camera, items: list[PlacedObject]) -> list:
        # (screen position, radius, color) for every placed fire and torch
        kinds = {"campfire": (LIGHT_RADIUS, (255, 225, 180)),
                 "torch": (int(GAME.light.torch_tiles * BLOCK_SIZE), GAME.light.torch_color)}
        return [(self._place(screen, camera, item), *kinds[item.kind]) for item in items if item.kind in kinds]

    def draw_dark(self, screen: pygame.Surface, tint: tuple, lights: list) -> None:
        self._mask.apply(screen, tint, lights)