# Living-World — Current Development Status

This file is a concise snapshot of what is present in the repository. Update it when meaningful systems are added, removed, or substantially changed. Do not turn it into a chronological development diary.

## Current foundation
- Python/Pygame application with a title screen, game states, camera, player controller, and rendering pipeline.
- Finite procedural world with wraparound coordinates.
- Chunk-based world loading and rendering.
- Seeded terrain generation using elevation, climate, rainfall, hydrology, soil, biomes, vegetation, geology, and minerals.
- Terrain height and movement/collision checks.
- Minimap and debug information.

## Implemented gameplay systems
Phase 1 (core player gameplay) is complete.
Phase 2 Is complete

### Player and interaction
- Movement, sprinting, and interaction targeting.
- Harvesting, scavenging, and shovel digging with regrowth or refill.
- Item registry, inventory, hotbar, and dropped items.
- Axe, pickaxe, and shovel with tool requirements and durability.
- Data-driven crafting recipes (no crafting stations yet).
- Placeable campfires (light and healing) and storage chests.

### Survival
- Health, hunger, stamina, eating, and activity-based hunger.
- Damage from starvation, fire, lightning, tornadoes, and predators.
- Death screen, respawn, and optional keep inventory.
- Tuning values in game/config/; content tables in game/content/.

### Menus and worlds
- Main menu, pause menu, and settings.
- Multiple named worlds with chosen or random seeds, and deletion.
- Spawning in any biome.

### Wildlife
- Species definitions, chunk-based spawning and streaming, and individual animal state.
- Roaming, threat avoidance, hunting, grazing, reproduction, aging, and death.
- Predators chase and attack the player.
- Carcasses, loot, and spatial grids for nearby queries.

### Environment
- Weather, lightning, and moving storms (tornado, hurricane, blizzard, sandstorm).
- Snow, wetness, flooding, vegetation recovery, and wildfire.
- Day/night and seasons.
- Water has kind, depth and frozen state, with wading and swimming.
- Caves with entrances, ore and torches

### Persistence
- One save file per world in `saves/worlds/`; settings in `saves/settings.json`.
- Saves player, survival values, inventory, world changes, placed objects, chest contents, animals, drops, weather, storms, and fires.
- Autosave and manual save. Damaged saves are reported and left untouched.

## Known issues and testing gaps
- Chunk generation causes brief slow frames while walking.
- Narrow windows: the crafting panel can cover inventory slots.
- Storms are checked by script only, not play-tested.

## Current code organization

See [ARCHITECTURE.md](ARCHITECTURE.md) for the module map and system relationships.

## Known scope boundaries

Do not describe the following as completed:
- Intelligent NPCs, settlements, economies, or civilizations.
- Combat, weapons, armor, building, or progression beyond basic tools.
- A complete ecosystem model.
- Full off-screen simulation of every world process.

Unloaded animal groups receive simplified catch-up when their chunks return.

## Development workflow notes

- Run the game from the repository root with `python -m game.main`.
- Make focused changes and test the affected behavior in-game.
- Preserve save compatibility when changing saved state.
- Update this file only when the implementation status materially changes.
