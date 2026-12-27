# Sorts things into square cells, so "what's near me?" only checks nearby cells

from typing import Any
import pygame

class SpatialGrid:
    def __init__(self, cell_size: int, world_width: int, world_height: int) -> None:
        self._cell: int = cell_size  # pixels
        self._columns: int = world_width // cell_size
        self._rows: int = world_height // cell_size
        self._cells: dict[tuple[int, int], list[Any]] = {}

    def insert(self, position: pygame.Vector2, item: Any) -> None:
        key = (int(position.x // self._cell) % self._columns, int(position.y // self._cell) % self._rows)
        self._cells.setdefault(key, []).append(item)

    def near(self, position: pygame.Vector2, radius: float) -> list[Any]:
        # Everything in the cells that the circle could touch (may include a bit extra)
        reach = int(radius // self._cell) + 1
        cx, cy = int(position.x // self._cell), int(position.y // self._cell)
        found: list[Any] = []
        for dx in range(-reach, reach + 1):
            for dy in range(-reach, reach + 1):
                key = ((cx + dx) % self._columns, (cy + dy) % self._rows)  # wraps
                found.extend(self._cells.get(key, ()))
        return found