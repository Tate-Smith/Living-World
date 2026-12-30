# Range checks, so a bad value fails loudly instead of breaking the world quietly

from dataclasses import fields

class ConfigError(ValueError):
    pass

def require(condition: bool, message: str) -> None:
    if not condition:
        raise ConfigError(f"Invalid config: {message}")

def require_range(name: str, value: float, low: float, high: float) -> None:
    require(low <= value <= high, f"{name} is {value}, expected {low} to {high}")

def require_no_negatives(config: object) -> None:
    # config is a dataclass made of section dataclasses
    for section in fields(config):
        values = getattr(config, section.name)
        for field in fields(values):
            value = getattr(values, field.name)
            if isinstance(value, (int, float)):
                require(value >= 0, f"{section.name}.{field.name} can't be negative")