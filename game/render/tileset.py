# Loads tile and plant art, including variants and animation frames.
#
# File names (the same for assets/tiles and assets/objects):
#   river.png                        one still image
#   river_0.png, river_1.png         animation frames
#   river-2.png, river-3.png         variants of river
#   river-2_0.png, river-2_1.png     an animated variant

import os
import pygame
from game.core.settings import BLOCK_SIZE

TILE_FOLDER = os.path.join("assets", "tiles")
PLANT_FOLDER = os.path.join("assets", "objects")
PLANT_SCALE = BLOCK_SIZE // 16  # 16 art pixels = one tile
KEY_COLOR = (255, 0, 255)  # treated as see-through, so don't use it in plant art

def frame_files(folder: str, name: str):
    # The files for one variant: numbered frames, or else a single image
    frames = []
    while os.path.exists(path := os.path.join(folder, f"{name}_{len(frames)}.png")):
        frames.append(path)
    single = os.path.join(folder, f"{name}.png")
    if not frames and os.path.exists(single):
        frames = [single]
    return frames

def variant_files(folder: str, name: str):
    # A list of variants, each a list of frame files
    name = name.replace(" ", "_")
    variants = [frame_files(folder, name)] if frame_files(folder, name) else []
    number = 2
    while files := frame_files(folder, f"{name}-{number}"):
        variants.append(files)
        number += 1
    return variants

class TileSet:
    def __init__(self, terrains: list, plants: list):
        self._tiles: dict = {}   # name -> variants -> frames
        self._plants: dict = {}
        self._shaded: dict = {}  # (name, variant, height) -> frames
        missing = []
        for terrain in terrains:
            name = terrain.get_name()
            files = variant_files(TILE_FOLDER, name)
            if not files:
                missing.append(f"{TILE_FOLDER}/{name.replace(' ', '_')}.png")
            self._tiles[name] = [[self._tile_image(f) for f in v] for v in files]
        for plant in plants:
            name = plant.get_name()
            files = variant_files(PLANT_FOLDER, name)
            if not files:
                missing.append(f"{PLANT_FOLDER}/{name.replace(' ', '_')}.png")
            self._plants[name] = [[self._plant_image(f) for f in v] for v in files]
        if missing:  # report them all at once
            raise FileNotFoundError("Missing art:\n  " + "\n  ".join(sorted(set(missing))))

    def _tile_image(self, path: str):
        image = pygame.image.load(path).convert()
        return pygame.transform.scale(image, (BLOCK_SIZE, BLOCK_SIZE))

    def _plant_image(self, path: str):
        art = pygame.image.load(path).convert_alpha()

        # Paint the art onto bright pink, then tell pygame to skip pink pixels
        image = pygame.Surface(art.get_size()).convert()
        image.fill(KEY_COLOR)
        image.blit(art, (0, 0))
        image = pygame.transform.scale_by(image, PLANT_SCALE)
        image.set_colorkey(KEY_COLOR)
        return image

    def largest_plant(self) -> int:
        # Longest side of any plant picture, in pixels
        return max(max(frame.get_size()) for variants in self._plants.values() for frames in variants for frame in frames)

    def tile(self, name: str, choice: int, height: int):
        # Shaded frames for one variant of a terrain. choice picks the variant.
        variants = self._tiles[name]
        key = (name, choice % len(variants), height)
        if key not in self._shaded:
            self._shaded[key] = [self._shade(f, height) for f in variants[key[1]]]
        return self._shaded[key]

    def plant(self, name: str, choice: int):
        variants = self._plants[name]
        return variants[choice % len(variants)]

    def _shade(self, image: pygame.Surface, height: int):
        # Higher ground is lighter
        shade = min(1.2, 0.8 + 0.008 * height)
        result = image.copy()
        if shade < 1:
            result.fill([int(255 * shade)] * 3, special_flags=pygame.BLEND_RGB_MULT)
        elif shade > 1:
            extra = image.copy()
            extra.fill([int(255 * (shade - 1))] * 3, special_flags=pygame.BLEND_RGB_MULT)
            result.blit(extra, (0, 0), special_flags=pygame.BLEND_RGB_ADD)
        return result