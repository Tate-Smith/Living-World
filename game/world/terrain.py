class Terrain:
    def __init__(self, name: str, color: tuple):
        self._name : str = name
        self._color : tuple = color

# Define some basic terrain types with their respective colors
GRASS = Terrain("grass", (80, 160, 60))
WATER = Terrain("water", (60, 110, 200))
STONE = Terrain("stone", (130, 130, 130))
SAND = Terrain("sand", (220, 200, 140))