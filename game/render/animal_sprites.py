# Loads animal art. Files look like "Deer walk_0.png" or "Deer-2 idle.png".

import os
import pygame
from game.render.tileset import PLANT_SCALE, KEY_COLOR

FOLDER = os.path.join("assets", "animals")
# Not every animal has every animation, so try these in order
FALLBACKS = {
    "idle": ("idle", "swim"),
    "walk": ("walk", "swim"),
    "run": ("run", "fast swim", "walk"),
    "swim": ("swim", "walk"),
    "fast swim": ("fast swim", "swim", "run"),
    "fly": ("fly", "run"),
}

class AnimalSprites:
    def __init__(self):
        self._cache: dict = {}  # (name, variant, action) -> (right frames, left frames)

    def _load(self, path: str):
        # Same method as the plants: paint the art onto bright pink,
        # then tell pygame to skip the pink pixels
        art = pygame.image.load(path).convert_alpha()
        image = pygame.Surface(art.get_size()).convert()
        image.fill(KEY_COLOR)
        image.blit(art, (0, 0))
        image = pygame.transform.scale_by(image, PLANT_SCALE)
        image.set_colorkey(KEY_COLOR)
        return image

    def _frames(self, name: str, variant: int, action: str):
        stem = name if variant == 1 else f"{name}-{variant}"
        for choice in FALLBACKS[action]:
            frames = []
            # Numbered animation frames: _0, _1, _2 ... until one is missing
            while os.path.exists(path := os.path.join(FOLDER, f"{stem} {choice}_{len(frames)}.png")):
                frames.append(self._load(path))
            if frames:
                return frames
            single = os.path.join(FOLDER, f"{stem} {choice}.png")  # a still image
            if os.path.exists(single):
                return [self._load(single)]
        raise FileNotFoundError(f"No art for {stem} {action} in {FOLDER}")

    def get(self, name: str, variant: int, action: str, facing_left: bool):
        # Loaded the first time it's needed, then remembered
        key = (name, variant, action)
        if key not in self._cache:
            right = self._frames(name, variant, action)
            left = [pygame.transform.flip(f, True, False) for f in right]  # mirror
            self._cache[key] = (right, left)
        return self._cache[key][facing_left]