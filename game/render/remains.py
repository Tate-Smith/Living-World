# Turns an animal's picture into its remains, so no extra art is needed

import pygame
from game.render.tileset import KEY_COLOR

RED = (230, 75, 65)     # multiplied with the animal's own colors
BLOOD = (105, 22, 24)

def make_remains(image: pygame.Surface):
    w, h = image.get_size()

    # Flatten it: a little wider and much shorter
    body = pygame.transform.scale(image, (int(w * 1.15), max(8, int(h * 0.45))))

    # Tint it red. The see-through pink gets tinted too, so work out what
    # color it became and skip that one instead.
    body.fill(RED, special_flags=pygame.BLEND_RGB_MULT)
    key = pygame.Surface((1, 1)).convert()
    key.fill(KEY_COLOR)
    key.fill(RED, special_flags=pygame.BLEND_RGB_MULT)
    body.set_colorkey(key.get_at((0, 0)))

    result = pygame.Surface((body.get_width() + 8, body.get_height() + 6)).convert()
    result.fill(KEY_COLOR)
    result.set_colorkey(KEY_COLOR)
    width, height = result.get_size()
    pygame.draw.ellipse(result, BLOOD, (0, height - 12, width, 12))  # pool underneath

    # Gashes: short slashes, drawn only where there is actually body
    solid = pygame.mask.from_surface(body)
    bw, bh = body.get_size()
    for i in range(3):
        start = bw // 4 + i * bw // 5
        for step in range(bh):
            x, y = start + step // 2, step
            if x < bw and solid.get_at((x, y)):
                body.fill(BLOOD, (x, y, 2, 1))

    result.blit(body, (4, height - bh - 3))
    for i in range(3):  # drops around the pool
        result.fill(BLOOD, (8 + i * max(1, width - 20) // 3, height - 3 - i % 2 * 3, 3, 2))
    return result