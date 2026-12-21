class Terrain:
    def __init__(self, name: str, color: tuple, solid: bool = False):
        self._name : str = name
        self._color : tuple = color
        self._solid : bool = solid  # Determines if the terrain is solid (impassable) or not

# Define some basic terrain types with their respective colors
GRASS = Terrain("grass", (80, 160, 60))
WATER = Terrain("water", (60, 110, 200))
STONE = Terrain("stone", (130, 130, 130), solid=True)
SAND = Terrain("sand", (220, 200, 140))
SNOW = Terrain("snow", (240, 240, 250))
TREE = Terrain("tree", (30, 100, 40), solid=True)