# Draws placed objects, and the light campfires give at night

import os
import pygame
from game.core.settings import BLOCK_SIZE
from game.core.camera import Camera
from game.entities.animal import offset_to
from game.render.tileset import PLANT_FOLDER, PLANT_SCALE
from game.world.placed import PlacedObject
from game.config.game import GAME

LIGHT_RADIUS = int(GAME.items.campfire_light_tiles * BLOCK_SIZE)
FLAME_MS = 200

def _load(name: str) -> pygame.Surface:
    art = pygame.image.load(os.path.join(PLANT_FOLDER, f"{name}.png")).convert_alpha()
    return pygame.transform.scale_by(art, PLANT_SCALE)

def _make_glow() -> pygame.Surface:
    # Circles from the dim edge to the bright middle
    glow = pygame.Surface((LIGHT_RADIUS * 2, LIGHT_RADIUS * 2))
    for radius in range(LIGHT_RADIUS, 0, -4):
        share = min(1.0, (1 - radius / LIGHT_RADIUS) * 1.6)
        color = [int(c * share) for c in (255, 225, 180)]
        pygame.draw.circle(glow, color, (LIGHT_RADIUS, LIGHT_RADIUS), radius)
    return glow

class PlacedView:
    def __init__(self) -> None:
        self._art: dict[str, list[pygame.Surface]] = {
            "campfire": [_load("campfire_0"), _load("campfire_1")],
            "chest": [_load("chest")],
        }
        self._glow: pygame.Surface = _make_glow()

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

    def draw_night(self, screen: pygame.Surface, camera: Camera,
                   items: list[PlacedObject], tint: tuple) -> None:
        # Build the darkness, brighten it around fires, then apply it once
        shade = pygame.Surface(screen.get_size())
        shade.fill(tint)
        for item in items:
            if item.kind == "campfire":
                place = self._place(screen, camera, item)
                spot = self._glow.get_rect(center=(int(place.x), int(place.y)))
                shade.blit(self._glow, spot, special_flags=pygame.BLEND_RGB_MAX)
        screen.blit(shade, (0, 0), special_flags=pygame.BLEND_RGB_MULT)