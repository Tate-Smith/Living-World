import pygame
from game.world.world import World
from game.core.camera import Camera
from game.config.game import GAME

class Player:
    def __init__(self, x : int, y : int):
        # Position
        self._pos = pygame.Vector2(x, y)
        self._speed : float = GAME.player.speed  # pixels per second

        # Apperance (will be changed later on)
        self._width : int = 16
        self._height : int = 16
        self._rect = pygame.Rect(x, y, self._width, self._height)

    def update(self):
        # Updates the position of the player
        self._rect.center = (round(self._pos.x), round(self._pos.y))

    def get_position(self):
        # Returns the position of the player
        return self._pos.copy() 

    def set_position(self, x: float, y: float):
        self._pos = pygame.Vector2(x, y)
        self.update()

    def wrap(self, size: pygame.Vector2):
        # Keeps the player inside the world and returns how far they jumped
        old = self._pos.copy()
        self._pos.x %= size.x
        self._pos.y %= size.y
        return self._pos - old   

    def move(self, direction : pygame.Vector2, dt : float, world : World):
        # Move the player in the given direction (pygame.Vector2) with delta time dt and check for collisions
        step : pygame.Vector2 = direction * self._speed * dt * world.speed_at(self._pos)

        for axis in [0, 1]:  # 0 = x-axis, 1 = y-axis
            remaining : float = step[axis]

            while remaining:
                move : float = max(-1.0, min(1.0, remaining))  # Move by at most 1 pixel at a time
                new_pos : pygame.Vector2 = self._pos.copy()
                new_pos[axis] += move

                if not world.can_move(self._pos, new_pos, self._width / 2):
                    break  # Stop moving in this direction if we hit a wall

                self._pos = new_pos
                remaining -= move

    def draw(self, screen : pygame.Surface, camera : Camera):
        # Draws the player to the screen, based on the camera's offset
        screen_pos : pygame.Vector2 = camera.apply(pygame.Vector2(self._rect.x, self._rect.y))
        screen_rect : pygame.Rect = pygame.Rect(screen_pos.x, screen_pos.y, self._width, self._height)
        pygame.draw.rect(screen, "red", screen_rect)