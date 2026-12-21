class TimeSystem:
    def __init__(self):
        self._time = 0  # Initialize the current time to zero
        self._time_scale = 1.0  # Time scale factor (1.0 = real-time, >1.0 = faster, <1.0 = slower)

    def update(self, dt : float):
        # Update the current time based on delta time and time scale
        self._time += dt * self._time_scale

    def set_time_scale(self, scale : float):
        # Set the time scale factor
        self._time_scale = scale

    def get_time(self):
        # Return the current time
        return self._time  