from game.entities.entity import Entity

class Interactions:
    def eat(self, entity : Entity, food : Entity):
        # Eat action of an Entity
        pass

    def attack(self, attacker : Entity, target : Entity):
        # Attack action of an Entity
        pass

    def reproduce(self, entity1 : Entity, entity2 : Entity):
        # Reproduce action of an Entity
        pass

    def interact(self, entity1 : Entity, entity2 : Entity):
        # Interact action of an Entity
        pass