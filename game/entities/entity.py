import pygame
from game.world.world import World

class Entity:
    def __init__(self, id: int, x: float, y: float, type: str):
        self._id = id
        self._position : pygame.Vector2 = pygame.Vector2(x, y)
        self._type = type

        self._health : int = 100
        self._energy : int = 100
        self._age : int = 0

        self._alive : bool = True

    def update(self, dt : float):
        # Updates the stats of the Entity
        pass

    def move(self, direction : pygame.Vector2, dt : float, world : World):
        # Updates the position of the Entity
        pass

    def die(self):
        # Kills the Entity
        self._alive = False

    def is_alive(self):
        # Checks if the Entity is still alive
        return self._alive

    def get_id(self):
        # Returns the ID number of the entity
        return self._id