from game.entities.entity import Entity

class Behavior:
    def __init__(self, entity : Entity):
        self._entity = entity
        self._current_behavior : str = "idle"

    def update(self):
        # Update the entity's behavior based on its state and environment
        pass

    def choose_behavior(self):
        # Logic to choose the next behavior based on the entity's state and environment
        pass