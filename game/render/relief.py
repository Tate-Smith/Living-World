# Makes height visible: slope lighting, cliff faces, ledge shadows and water depth color.
# Everything here draws on one tile picture and never changes the world.

from bisect import bisect_right
import pygame
from game.config.game import GAME
from game.core.settings import BLOCK_SIZE
from game.render.sun import Sun
from game.content.terrain import PIT_DROP

EDGE: tuple[int, int, int] = (40, 30, 20)    # thin ledge lines
ROCK_FACE: tuple[int, int, int] = (95, 80, 66)
ROCK_CRACK: tuple[int, int, int] = (65, 53, 44)

def brighten(frame: pygame.Surface, factor: float) -> None:
    # Below 1 darkens, above 1 lightens
    if factor < 1:
        frame.fill([int(255 * factor)] * 3, special_flags=pygame.BLEND_RGB_MULT)
    elif factor > 1:
        extra = frame.copy()
        extra.fill([min(255, int(255 * (factor - 1)))] * 3, special_flags=pygame.BLEND_RGB_MULT)
        frame.blit(extra, (0, 0), special_flags=pygame.BLEND_RGB_ADD)

def slope_factor(slope_x: float, slope_y: float, sun: Sun) -> float:
    # Ground rising toward the sun faces away from it, so it's darker
    view = GAME.relief
    toward_sun = slope_x * sun.x + slope_y * sun.y
    steepness = max(-1.0, min(1.0, toward_sun / view.hillshade_meters))
    return 1 - steepness * view.hillshade_strength * sun.strength

def depth_factor(depth: float) -> float:
    view = GAME.relief
    return view.depth_shades[bisect_right(view.depth_bands, depth)]

def draw_ledges(frame: pygame.Surface, grid: list, hx: int, hy: int, variation: int, rocky: bool, sun: Sun) -> None:
    # grid is the chunk's bordered height grid. A drop too tall to climb is a cliff.
    # rocky = a steep slope, which gets a short rock face even though you can climb it
    view, climb = GAME.relief, GAME.player.max_climb_levels
    size = BLOCK_SIZE
    height = grid[hy][hx]
    below, above = height - grid[hy + 1][hx], grid[hy - 1][hx] - height
    left, right = grid[hy][hx - 1] - height, grid[hy][hx + 1] - height

    _shadows(frame, sun, above, -below, left, right)

    # Sides and top of a raised tile
    if above < 0:
        frame.fill(EDGE, (0, 0, size, 2))
    if left < 0:
        frame.fill(EDGE, (0, 0, 5 if -left > climb else 2, size))
    if right < 0:
        width = 5 if -right > climb else 2
        frame.fill(EDGE, (size - width, 0, width, size))

    # The south side faces the viewer
    face = 0
    if below >= PIT_DROP // 2:  # the lip of a pit: its wall is drawn inside the pit
        frame.fill(EDGE, (0, size - 2, size, 2))
        return
    if below > climb:  # a real cliff, taller for a bigger drop
        face = min(view.face_max_px, view.face_px_per_level * below)
    elif below > 0 and rocky:
        face = view.steep_face_px
    if face:
        _rock_face(frame, face, variation)
    elif below > 0:  # a gentle step
        frame.fill(EDGE, (0, size - 4, size, 4))

def draw_pit(frame: pygame.Surface, grid: list, hx: int, hy: int, variation: int) -> None:
    # Looking down into a pit you see its far (north) wall, and dark edges
    size, height = BLOCK_SIZE, grid[hy][hx]
    if grid[hy - 1][hx] - height >= PIT_DROP // 2:
        _rock_face(frame, GAME.relief.face_max_px // 2 + 2, variation)
        frame.blit(pygame.transform.flip(frame, False, True), (0, 0))  # move the face to the top
    if grid[hy][hx - 1] > height:
        frame.fill(EDGE, (0, 0, 3, size))
    if grid[hy][hx + 1] > height:
        frame.fill(EDGE, (size - 3, 0, 3, size))

def _shadows(frame: pygame.Surface, sun: Sun, north: int, south: int, west: int, east: int) -> None:
    # north etc. = how many levels higher that neighbor is. Higher ground on the
    # sun's side casts a shadow onto this tile.
    view, size = GAME.relief, BLOCK_SIZE
    shade = [int(255 * (1 - (1 - view.shadow_brightness) * sun.strength))] * 3
    for levels, toward_sun, side in ((north, -sun.y, "north"), (south, sun.y, "south"),
                                     (west, -sun.x, "west"), (east, sun.x, "east")):
        if levels <= 0 or toward_sun <= 0:
            continue
        width = min(view.shadow_max_px, round(view.shadow_px * min(levels, 3) * sun.length * toward_sun))
        if width <= 0:
            continue
        area = {"north": (0, 0, size, width), "south": (0, size - width, size, width),
                "west": (0, 0, width, size), "east": (size - width, 0, width, size)}[side]
        frame.fill(shade, area, special_flags=pygame.BLEND_RGB_MULT)

def _rock_face(frame: pygame.Surface, face: int, variation: int) -> None:
    size = BLOCK_SIZE
    top = size - face
    frame.fill(ROCK_FACE, (0, top, size, face))
    for i in range(4):  # cracks, placed differently on each tile
        x = (variation + i * 9) % (size - 2)
        frame.fill(ROCK_CRACK, (x, top + 2 + (variation >> i) % 3, 2, max(1, face - 6)))
    frame.fill(EDGE, (0, top, size, 2))
    frame.fill(EDGE, (0, size - 2, size, 2))