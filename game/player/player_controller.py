import pygame
from game.player.player import Player
from game.world.world import World

class PlayerController:
    def __init__(self, player : Player):
        self._player = player

    def handle_input(self, dt : float, world : World):
        # Basic character and movement mechanics
        keys = pygame.key.get_pressed()
        dy, dx = 0, 0
        if keys[pygame.K_w] or keys[pygame.K_UP]:
            dy -= 1
        if keys[pygame.K_s] or keys[pygame.K_DOWN]:
            dy += 1
        if keys[pygame.K_a] or keys[pygame.K_LEFT]:
            dx -= 1
        if keys[pygame.K_d] or keys[pygame.K_RIGHT]:
            dx += 1
        
        # Makes sure diagonal speed is the same
        dir = pygame.Vector2(dx, dy)
        if dir.length_squared() > 0:
            dir = dir.normalize()
        
        # Update the players position
        self._player.move(dir, dt, world)