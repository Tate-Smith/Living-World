# What each plant gives you when harvested.
# This is a plain data table, so balancing the game means editing numbers here
# and nothing else. To make a new plant harvestable, add one line.

# plant name -> (hits needed, resource you get, how much)
# The plant names must match the names in plants.py.
HARVEST = {
    "oak":         (3, "wood", 4),
    "pine":        (3, "wood", 4),
    "jungle tree": (4, "wood", 6),
    "cactus":      (2, "cactus pulp", 2),
    "shrub":       (1, "berries", 2),
    "tuft":        (1, "fiber", 1),
    "reeds":       (1, "reeds", 2),
    "flower":      (1, "flowers", 1),
    "boulder":     (4, "stone", 3),
    "coal ore":    (4, "coal", 3),
    "iron ore":    (5, "iron", 2),
    "copper ore":  (5, "copper", 2),
    "gold ore":    (6, "gold", 1),
    "loose rock":  (1, "stone", 1),
}