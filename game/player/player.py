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

    def get_position(self):
        return self._pos.copy()    

    def move(self, direction, dt, world,):
        # Move the player in the given direction (pygame.Vector2) with delta time dt and check for collisions
        step = direction * self._speed * dt * world.speed_at(self._pos)

        for axis in [0, 1]:  # 0 = x-axis, 1 = y-axis
            remaining = step[axis]

            while remaining:
                move = max(-1.0, min(1.0, remaining))  # Move by at most 1 pixel at a time
                new_pos = self._pos.copy()
                new_pos[axis] += move

                if not world.can_move(self._pos, new_pos, self._width / 2):
                    break  # Stop moving in this direction if we hit a wall

                self._pos = new_pos
                remaining -= move

    def draw(self, screen, camera):
        # Draws the player to the screen, based on the camera's offset
        screen_pos = camera.apply(pygame.Vector2(self._rect.x, self._rect.y))
        screen_rect = pygame.Rect(screen_pos.x, screen_pos.y, self._width, self._height)
        pygame.draw.rect(screen, "red", screen_rect)