# Prints the game's tuning constants, so a config move can be checked with diff
import importlib

MODULES: tuple[str, ...] = (
    "game.core.settings", "game.core.survival_settings", "game.core.game",
    "game.player.interaction", "game.player.digging", "game.player.furniture",
    "game.items.dropped", "game.render.placed_view", "game.systems.time_system",
    "game.systems.weather_system", "game.systems.wildfire", "game.systems.environment",
    "game.entities.survival", "game.entities.animal", "game.entities.animal_manager",
    "game.world.map", "game.world.growth",
)

def main() -> None:
    for module_name in MODULES:
        module = importlib.import_module(module_name)
        for name, value in sorted(vars(module).items()):
            if name.isupper() and isinstance(value, (int, float, tuple, dict)):
                print(f"{module_name}.{name} = {value!r}")

if __name__ == "__main__":
    main()