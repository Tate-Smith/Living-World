import pygame

class Chunk:
    # One square peice of the world according to the chunk size
    def __init__(self, tiles : list, heights : list):
        self._tiles = tiles
        self._heights = heights
        self._surface = None # The chunks image
        self._loaded_at = pygame.time.get_ticks()
        self._animated: list = []  # (x, y, terrain, height) of moving tiles

    def get_tiles(self):
        return self._tiles.copy()

    def get_heights(self):
        return self._heights.copy()

    def get_surface(self):
        return self._surface

    def set_surface(self, surface : pygame.Surface):
        self._surface = surface

    def get_loaded_at(self):
        return self._loaded_at

    def set_animated(self, animated : list):
        self._animated = animated

    def append_to_animated(self, data : tuple):
        self._animated.append(data)

    def get_animated(self):
        return self._animated.copy()