# Forgets cached generation results, which were made with the last world's settings

from game.world.cache import clear_remembered
from game.world.geology import make_plates, make_volcanoes
from game.world.elevation import volcano_peaks
from game.world.hydrology import water_map
from game.world.rainfall import moisture_map

def clear_generation_caches() -> None:
    clear_remembered()
    for cached in (make_plates, make_volcanoes, volcano_peaks, water_map, moisture_map):
        cached.cache_clear()