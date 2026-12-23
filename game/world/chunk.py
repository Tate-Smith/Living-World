import pygame

class Chunk:
    # One square piece of the world, CHUNK_SIZE tiles on each side
    def __init__(self, x0: int, y0: int, tiles: list, heights: list, plants: list):
        self._x0 = x0  # world position of the top-left tile
        self._y0 = y0
        self._tiles = tiles
        self._heights = heights  # has one extra tile on every side
        self._plants = plants    # plant ids
        self._surface = None     # the chunk's image, drawn later
        self._loaded_at = pygame.time.get_ticks()
        self._animated: list = []  # (x, y, frames) of moving tiles
        self._sprites: list = []   # (x, foot y, frames) of plants drawn each frame

    def get_origin(self):
        return self._x0, self._y0

    def get_tiles(self):
        return self._tiles

    def get_heights(self):
        return self._heights

    def get_plants(self):
        return self._plants

    def get_loaded_at(self):
        return self._loaded_at

    def get_surface(self):
        return self._surface

    def get_animated(self):
        return self._animated

    def get_sprites(self):
        return self._sprites

    def set_image(self, surface: pygame.Surface, animated: list, sprites: list):
        # Stores everything _render_chunk produced
        self._surface = surface
        self._animated = animated
        self._sprites = sprites