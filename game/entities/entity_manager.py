from game.entities.entity import Entity

class EntityManager:
    def __init__(self):
        self._entities : list = {}

    def add_entity(self, entity: Entity):
        # Add an entity to the manager
        self._entities[entity.get_id()] = entity

    def remove_entity(self, entity: Entity):
        # Remove an entity from the manager
        self._entities.pop(entity.get_id(), None)

    def get_entity(self, entity_id: int):
        # Retrieve an entity by its ID
        return self._entities.get(entity_id)

    def update(self, dt : float):
        # Update all entities managed by the EntityManager
        for entity in self._entities.values():
            if entity.is_alive():
                entity.update(dt)