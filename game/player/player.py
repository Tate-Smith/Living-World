import pygame

class Player:
    def __init__(self, x, y):
        # Position
        self._pos = pygame.Vector2(x, y)
        self._speed : float = 300.0  # pixels per second

        # Apperance (will be changed later on)
        self._width : int = 32
        self._height : int = 32
        self._rect = pygame.Rect(x, y, self._width, self._height)

    def update(self):
        self._rect.center = (round(self._pos.x), round(self._pos.y))

    def draw(self, screen, camera):
        # Draws the player to the screen, based on the camera's offset
        screen_pos = camera.apply(pygame.Vector2(self._rect.x, self._rect.y))
        screen_rect = pygame.Rect(screen_pos.x, screen_pos.y, self._width, self._height)
        pygame.draw.rect(screen, "red", screen_rect)