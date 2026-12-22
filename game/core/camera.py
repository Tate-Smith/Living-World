import pygame

class Camera:
    def __init__(self, view_width : int, view_height : int):
        self._offset : pygame.Vector2 = pygame.Vector2(0, 0)
        self._center : pygame.Vector2 = pygame.Vector2(view_width / 2, view_height / 2)

    def snap_to(self, target):
        # Jump the camera to the target position without smoothing
        self._offset = target - self._center

    def get_offset(self):
        # Returns the current camera offset
        return self._offset.copy()

    def adjust_center(self, view_width : int, view_height : int):
        # Adjust the center of the camera when the window is resized
        self._center : pygame.Vector2 = pygame.Vector2(view_width / 2, view_height / 2)

    def update(self, player_pos : pygame.Vector2, dt : float, smoothing : int =5):
        # Always put the character in the center of the screen, but trails slightly
        player_offset : pygame.Vector2 = player_pos - self._center
        self._offset += (player_offset - self._offset) * min(1, smoothing * dt)

    def apply(self, world_pos : pygame.Vector2):
        # Converts a world position to a position on the screen
        return world_pos - self._offset
    
    def shift(self, delta: pygame.Vector2):
        # Moves instantly, to follow a player who wrapped
        self._offset += delta