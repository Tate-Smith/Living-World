# Range checks, so a bad value fails loudly instead of breaking the world quietly

class ConfigError(ValueError):
    pass

def require(condition: bool, message: str) -> None:
    if not condition:
        raise ConfigError(f"Invalid config: {message}")

def require_range(name: str, value: float, low: float, high: float) -> None:
    require(low <= value <= high, f"{name} is {value}, expected {low} to {high}")