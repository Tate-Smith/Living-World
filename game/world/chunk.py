# One square piece of the world: data only, no images

import pygame

class Chunk:
    def __init__(self, x0: int, y0: int, tiles: list, heights: list, plants: list, water_kinds: list, depths: list,
                 elevations: list, slopes_x: list, slopes_y: list) -> None:
        self._x0: int = x0  # world position of the top-left tile
        self._y0: int = y0
        self._tiles: list = tiles
        self._heights: list = heights  # has one extra tile on every side
        self._plants: list = plants    # plant ids
        self._water_kinds: list = water_kinds
        self._depths: list = depths    # water depth in meters
        self._elevations: list = elevations  # surface height in meters
        self._loaded_at: int = pygame.time.get_ticks()
        # Notes for whoever draws this chunk
        self._redraw: int = 0       # 0 = no change, 1 = redraw soon, 2 = redraw now
        self._new_burns: list = []  # (x, y) inside the chunk
        self._slopes_x: list = slopes_x      # meters per tile, rising to the east
        self._slopes_y: list = slopes_y      # meters per tile, rising to the south

    def get_origin(self) -> tuple[int, int]:
        return self._x0, self._y0

    def get_water_kinds(self) -> list:
        return self._water_kinds

    def get_depths(self) -> list:
        return self._depths

    def get_tiles(self) -> list:
        return self._tiles

    def get_heights(self) -> list:
        return self._heights

    def get_plants(self) -> list:
        return self._plants

    def get_loaded_at(self) -> int:
        return self._loaded_at

    def request_redraw(self, now: bool) -> None:
        self._redraw = max(self._redraw, 2 if now else 1)

    def get_redraw(self) -> int:
        return self._redraw

    def add_burn(self, x: int, y: int) -> None:
        # Burns are listed separately, so one tile can be patched cheaply
        self._new_burns.append((x, y))

    def take_burns(self) -> list:
        burns, self._new_burns = self._new_burns, []
        return burns

    def clear_changes(self) -> None:
        # Called after a full redraw
        self._redraw = 0
        self._new_burns.clear()

    def get_elevations(self) -> list:
        return self._elevations

    def get_slopes_x(self) -> list:
        return self._slopes_x

    def get_slopes_y(self) -> list:
        return self._slopes_y