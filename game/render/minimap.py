# Draws the part of the overview picture around the player

import numpy as np
import pygame
import math
from game.core.settings import BLOCK_SIZE
from game.systems.weather_system import shortest

SCREEN_SIZE = 220              # minimap width and height on screen
ZOOMS = [32, 64, 96, 128, 256]  # overview pixels shown: about 310, 625 and 940 tiles

class Minimap:
    def __init__(self, colors: np.ndarray):
        # swapaxes because pygame expects (x, y) order
        self._image = pygame.surfarray.make_surface(colors.swapaxes(0, 1)).convert()
        self._size: int = self._image.get_width()
        self._zoom: int = 2  # position in ZOOMS
        self._visible: bool = True
        self._label = pygame.font.Font(None, 18)

    def zoom(self, step: int):
        # -1 = closer, +1 = farther out
        self._zoom = max(0, min(len(ZOOMS) - 1, self._zoom + step))

    def toggle(self):
        self._visible = not self._visible

    def set_visible(self, visible: bool) -> None:
        self._visible = visible

    def draw_sites(self, screen: pygame.Surface, pos: pygame.Vector2, world_size: pygame.Vector2,
                   sites: list[tuple[int, int, tuple[int, int, int]]]) -> None:
        # Diamonds for places you've found: (tile x, tile y, color)
        if not self._visible:
            return
        view = min(ZOOMS[self._zoom], self._size)
        per_tile = SCREEN_SIZE / view * self._size / (world_size.x / BLOCK_SIZE)
        area = pygame.Rect(screen.get_width() - SCREEN_SIZE - 10, 10, SCREEN_SIZE, SCREEN_SIZE)
        for x, y, color in sites:
            cx = area.centerx + shortest(x - pos.x / BLOCK_SIZE, world_size.x // BLOCK_SIZE) * per_tile
            cy = area.centery + shortest(y - pos.y / BLOCK_SIZE, world_size.y // BLOCK_SIZE) * per_tile
            if area.inflate(-8, -8).collidepoint(cx, cy):
                points = [(cx, cy - 5), (cx + 5, cy), (cx, cy + 5), (cx - 5, cy)]
                pygame.draw.polygon(screen, color, points)
                pygame.draw.polygon(screen, "black", points, 1)

    def draw(self, screen: pygame.Surface, pos: pygame.Vector2, world_size: pygame.Vector2):
        if not self._visible:
            return
        view = min(ZOOMS[self._zoom], self._size)
        # Top-left corner of the area to show, with the player in the middle
        left = int(pos.x / world_size.x * self._size) - view // 2
        top = int(pos.y / world_size.y * self._size) - view // 2

        # Paste neighboring copies of the world too, so it wraps at the edges
        crop = pygame.Surface((view, view))
        for i in (-1, 0, 1):
            for j in (-1, 0, 1):
                crop.blit(self._image, (i * self._size - left, j * self._size - top))

        x, y = screen.get_width() - SCREEN_SIZE - 10, 10
        screen.blit(pygame.transform.scale(crop, (SCREEN_SIZE, SCREEN_SIZE)), (x, y))
        pygame.draw.rect(screen, "black", (x, y, SCREEN_SIZE, SCREEN_SIZE), 2)
        center = (x + SCREEN_SIZE // 2, y + SCREEN_SIZE // 2)  # you are here
        pygame.draw.circle(screen, "white", center, 5)
        pygame.draw.circle(screen, "red", center, 3)

    def draw_storms(self, screen: pygame.Surface, pos: pygame.Vector2,
                    world_size: pygame.Vector2, storms: list):
        if not self._visible:
            return
        view = min(ZOOMS[self._zoom], self._size)
        per_tile = SCREEN_SIZE / view * self._size / (world_size.x / BLOCK_SIZE)
        area = pygame.Rect(screen.get_width() - SCREEN_SIZE - 10, 10, SCREEN_SIZE, SCREEN_SIZE)
        inner = area.inflate(-22, -22)  # keeps icons fully on the map
        screen.set_clip(area)
        for storm in storms:
            x, y = storm.get_position()
            dx = shortest(x - pos.x / BLOCK_SIZE, world_size.x // BLOCK_SIZE)
            dy = shortest(y - pos.y / BLOCK_SIZE, world_size.y // BLOCK_SIZE)
            cx, cy = area.centerx + dx * per_tile, area.centery + dy * per_tile
            if storm.get_kind() == "hurricane":  # ring showing how far it reaches
                pygame.draw.circle(screen, (210, 225, 255), (cx, cy),
                                   storm.get_radius() * per_tile, 1)
            # Storms off the map stick to the edge, pointing the way
            icon = (max(inner.left, min(inner.right, cx)),
                    max(inner.top, min(inner.bottom, cy)))
            self._storm_icon(screen, storm.get_kind(), storm.get_level(), icon)
        screen.set_clip(None)

    def _storm_icon(self, screen: pygame.Surface, kind: str, level: int, spot: tuple):
        x, y = spot
        # Color shows the level: yellow (weak) to purple (extreme)
        color = [(255, 230, 60), (255, 170, 30), (255, 100, 30),
                 (230, 40, 40), (190, 50, 220)][level - 1]
        pygame.draw.circle(screen, (20, 20, 30), spot, 11)
        pygame.draw.circle(screen, color, spot, 11, 2)
        if kind == "tornado":  # stacked bars that narrow into a funnel
            for i, (width, lean) in enumerate([(14, 0), (11, 1), (8, -1), (5, 1), (2, 0)]):
                top = y - 7 + i * 3
                pygame.draw.line(screen, "white", (x - width / 2 + lean, top),
                                 (x + width / 2 + lean, top), 2)
        elif kind == "blizzard":  # snowflake
            for i in range(3):
                dx, dy = 7 * math.cos(i * math.pi / 3), 7 * math.sin(i * math.pi / 3)
                pygame.draw.line(screen, "white", (x - dx, y - dy), (x + dx, y + dy), 2)
        elif kind == "sandstorm":  # blowing sand
            for row, length in ((-5, 10), (0, 14), (5, 8)):
                points = [(x - length / 2 + i * length / 4, y + row + (i % 2) * 2)
                          for i in range(5)]
                pygame.draw.lines(screen, (235, 200, 130), False, points, 2)
        elif kind == "wildfire":  # flame
            pygame.draw.polygon(screen, (255, 120, 20), [(x - 6, y + 6), (x - 3, y - 2),
                                (x, y + 1), (x + 2, y - 8), (x + 6, y + 6)])
            pygame.draw.polygon(screen, (255, 230, 90),
                                [(x - 3, y + 6), (x + 1, y - 1), (x + 3, y + 6)])
        else:  # an eye with two spiral arms that slowly turn
            spin = pygame.time.get_ticks() / 500
            for arm in (0, math.pi):
                points = [(x + math.cos(spin + arm + i * 0.45) * (2 + i),
                           y + math.sin(spin + arm + i * 0.45) * (2 + i)) for i in range(8)]
                pygame.draw.lines(screen, "white", False, points, 2)
            pygame.draw.circle(screen, "white", spot, 2)
        number = self._label.render(str(level), True, "white", (20, 20, 30))
        screen.blit(number, (x + 6, y + 3))