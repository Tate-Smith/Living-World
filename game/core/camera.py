import pygame

class Camera:
    def __init__(self, view_width, view_height):
        self._offset = pygame.Vector2(0, 0)
        self._center = pygame.Vector2(view_width / 2, view_height / 2)

    def update(self, player_pos):
        # Always put the character in the center of the screen
        self._offset = player_pos - self._center

    def apply(self, world_pos):
        # Converts a world position to a position on the screen
        return world_pos - self._offset