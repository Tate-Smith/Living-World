# Where the sun is, which decides how slopes are lit and which way shadows fall

import math
from dataclasses import dataclass
from game.config.game import GAME
from game.config.simulation import SIM
from game.config.world import active

SEASON_STEPS: int = 16  # shadows are updated this often per year

@dataclass(frozen=True)
class Sun:
    x: float         # toward the sun on screen: + is east
    y: float         # + is south (down the screen)
    strength: float  # 0 = no shadows (night), 1 = full
    length: float    # shadow length multiplier

FIXED: Sun = Sun(-1.0, -1.0, 1.0, 1.0)  # steady light from the northwest, used under water
NIGHT: Sun = Sun(0.0, 0.0, 0.0, 1.0)

def sun_at(hour: float, season: float, y_share: float) -> Sun:
    # y_share = how far down the world, 0 to 1. Time moves in steps, so chunks
    # are only redrawn now and then.
    config, clock = GAME.sun, SIM.time
    hour = round(hour / config.step_hours) * config.step_hours
    season = round(season * SEASON_STEPS) / SEASON_STEPS
    day = (hour - clock.dawn) / (clock.dusk - clock.dawn)  # 0 = sunrise, 1 = sunset
    if not 0 < day < 1:
        return NIGHT
    # The sun is overhead in the middle of the warm band, which moves with the seasons
    overhead = 0.5 - active().climate.season_shift * math.sin(2 * math.pi * season)
    away = math.sin(2 * math.pi * (y_share - overhead))  # negative = north of the sun
    height = math.sin(math.pi * day)                     # highest at midday
    altitude = height * (1 - config.latitude_drop * abs(away))
    length = min(config.max_length, 1 / max(altitude, 0.05))  # low sun = long shadows
    return Sun(math.cos(math.pi * day), -away, min(1.0, height * 3), length)