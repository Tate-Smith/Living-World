# Numbers for every storm and wildfire level

# radius = reach in tiles, push = force on you (compare with player speed)
# Higher levels of tornado, blizzard and sandstorm move more slowly
STORM_TABLES: dict[str, dict[int, dict[str, float]]] = {
    "tornado": {  # size: funnel size on screen, damage: tiles torn up
        1: {"radius": 14, "speed": 3.5, "pull": 80,  "damage": 2,  "size": 0.6},
        2: {"radius": 20, "speed": 3.0, "pull": 140, "damage": 3,  "size": 1.0},
        3: {"radius": 28, "speed": 2.5, "pull": 210, "damage": 5,  "size": 1.6},
        4: {"radius": 38, "speed": 2.0, "pull": 290, "damage": 7,  "size": 2.3},
        5: {"radius": 50, "speed": 1.5, "pull": 390, "damage": 10, "size": 3.2},
    },
    "hurricane": {  # rain: 0 to 1, dark: extra darkness, hits: knock-downs
        1: {"radius": 350, "speed": 7, "rain": 0.45, "wind": 12, "push": 30,  "dark": 0.00, "hits": 1},
        2: {"radius": 450, "speed": 7, "rain": 0.60, "wind": 20, "push": 65,  "dark": 0.03, "hits": 2},
        3: {"radius": 550, "speed": 8, "rain": 0.75, "wind": 30, "push": 110, "dark": 0.07, "hits": 4},
        4: {"radius": 700, "speed": 8, "rain": 0.90, "wind": 42, "push": 170, "dark": 0.11, "hits": 6},
        5: {"radius": 850, "speed": 9, "rain": 1.00, "wind": 56, "push": 240, "dark": 0.15, "hits": 9},
    },
    "blizzard": {  # haze: how hard it is to see and walk, 0 to 1
        level: {"radius": 60 + 30 * level, "speed": 4.5 - 0.5 * level, "wind": 10 + 8 * level, "push": 20 * level, "haze": 0.2 * level}
        for level in range(1, 6)
    },
    "sandstorm": {
        level: {"radius": 50 + 30 * level, "speed": 5.5 - 0.6 * level, "wind": 14 + 8 * level, "push": 25 * level, "haze": 0.2 * level}
        for level in range(1, 6)
    },
}
# Seconds each storm lasts, for levels 1 to 5
LIFETIMES: dict[str, list[float]] = {
    "tornado":   [45, 65, 85, 105, 125],
    "hurricane": [240, 330, 420, 510, 600],
    "blizzard":  [180, 240, 300, 360, 420],
    "sandstorm": [180, 240, 300, 360, 420],
}
# level -> (chance to spread each step, farthest it can travel in tiles)
FIRE_LEVELS: dict[int, tuple[float, int]] = {1: (0.10, 8), 2: (0.14, 14), 3: (0.19, 22), 4: (0.25, 32), 5: (0.33, 45)}