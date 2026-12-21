class WeatherSystem:
    def __init__(self):
        self._temperature : float = 20.0  # Default temperature in Celsius
        self._wind_speed : float = 5.0  # Default wind speed in m/s
        self._precipitation : float = 0.0  # Default precipitation in mm/h
        self._weather_conditions : str = "Clear"  # Default weather condition

    def update(self, dt : float):
        # Update the current weather stats
        pass

    def change_weather(self, conditions : str):
        # Change the weather conditions
        self._weather_conditions = conditions