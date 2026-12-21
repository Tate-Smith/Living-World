class Terrain:
    def __init__(self, name: str, color: tuple, solid: bool = False, speed: float = 1.0):
        self._name : str = name
        self._color : tuple = color
        self._solid : bool = solid  # Determines if the terrain is solid (impassable) or not
        self._speed : float = speed  # Movement speed modifier for this terrain type (1.0 = normal speed)

    def get_speed(self):
        # Returns the movement speed modifier for this terrain type
        return self._speed

    def get_color(self):
        # Returns the color of this terrain type for rendering purposes
        return self._color

    def get_solid(self):
        # Returns whether this terrain type is solid (impassable) or not
        return self._solid

# Define some basic terrain types with their respective colors
GRASS = Terrain("grass", (80, 160, 60))
WATER = Terrain("water", (60, 110, 200), speed=0.5)  # Slower movement on water
STONE = Terrain("stone", (130, 130, 130), solid=True)
SAND = Terrain("sand", (220, 200, 140))
SNOW = Terrain("snow", (240, 240, 250))
TREE = Terrain("tree", (30, 100, 40), solid=True)