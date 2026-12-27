# The clock: what time of day it is, and how dark that makes it

DAY_SECONDS = 1200  # one full day in real seconds (20 minutes)
START_HOUR = 8.0
DAWN, DUSK = 6.0, 20.0  # middle of sunrise and sunset
TWILIGHT = 2.0          # hours that sunrise and sunset take
NIGHT_COLOR = (80, 95, 150)  # the screen is multiplied by this at midnight

class TimeSystem:
    def __init__(self):
        self._time = START_HOUR / 24 * DAY_SECONDS  # seconds since day 1 began

    def update(self, dt: float):
        self._time += dt

    def skip_hours(self, hours: float):
        self._time += hours / 24 * DAY_SECONDS

    def get_time(self):
        return self._time

    def set_time(self, seconds: float):
        self._time = seconds

    def get_hour(self):
        return (self._time / DAY_SECONDS * 24) % 24

    def get_day(self):
        return int(self._time // DAY_SECONDS) + 1

    def is_night(self):
        return not DAWN <= self.get_hour() < DUSK

    def get_darkness(self):
        # 0 = full daylight, 1 = full night, with smooth sunrise and sunset
        hour = self.get_hour()
        light = min((hour - DAWN) / TWILIGHT + 0.5, (DUSK - hour) / TWILIGHT + 0.5)
        return 1 - max(0.0, min(1.0, light))

    def get_tint(self):
        # Color to multiply the screen by
        dark = self.get_darkness()
        return tuple(int(255 - (255 - channel) * dark) for channel in NIGHT_COLOR)

    def describe(self):
        hour = self.get_hour()
        return f"Day {self.get_day()}, {int(hour):02d}:{int(hour % 1 * 60):02d}"