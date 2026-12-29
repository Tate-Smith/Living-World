# Living-World — Current Development Status

This file is a concise snapshot of what is present in the repository. Update it when meaningful systems are added, removed, or substantially changed. Do not turn it into a chronological development diary.

## Current foundation

- Python/Pygame application with a main game loop, camera, player controller, and rendering pipeline.
- Finite procedural world with wraparound coordinates.
- Chunk-based world loading and rendering.
- Seeded terrain generation using elevation, climate, rainfall, hydrology, soil, biomes, vegetation, geology, and minerals.
- Terrain height and movement/collision checks.
- Minimap and debug information for chunks, terrain, climate, biome, weather, water, and animals.

## Implemented gameplay systems

### Player and interaction
- Player movement and camera following.
- Interaction targeting and harvesting.
- Inventory, hotbar, dropped items, and item registry.
- Harvesting/scavenging interactions and visual effects.

### Wildlife
- Species definitions with habitats, group sizes, movement types, speeds, flight, hunting relationships, and spawn weights.
- Chunk-based animal spawning and streaming.
- Individual animal state including age, hunger, rest, fleeing, and breeding cooldown.
- Basic roaming, threat avoidance, predator/prey behavior, grazing, hunting, reproduction, aging, and death.
- Carcasses, loot, and animal save/load.
- Spatial grids for nearby-entity queries.

### Environment
- Local weather, precipitation, wind, lightning, and moving storms.
- Tornadoes, hurricanes, blizzards, and sandstorms.
- Snow accumulation/melting, ground wetness, flooding, and vegetation recovery.
- Wildfire system.
- Day/night and seasonal progression.

### Persistence
- Save/load support for player position, season/time, inventory, world changes, environment, animals, and dropped items.
- Autosaving and manual saving.
- Some loaders provide defaults for older save formats.

## Current code organization

See [ARCHITECTURE.md](ARCHITECTURE.md) for the module map and system relationships.

## Known scope boundaries

The repository currently contains a substantial procedural environment and wildlife simulation, but the broader vision is not yet fully implemented.

Do not describe the following as completed systems unless the code has since been updated:
- Intelligent NPCs with detailed individual lives.
- Settlements, towns, cultures, economies, or civilizations.
- Long-term civilization history and autonomous societal development.
- A complete ecosystem model with all desired ecological feedback loops.
- A comprehensive crafting, building, or progression system.
- Full persistence/off-screen simulation of every world process.

Some unloaded animal groups receive simplified catch-up when their chunks return; this is not yet a fully continuous simulation of every animal and environmental process across the entire planet.

## Development workflow notes

- Run the game from the repository root with `python -m game.main`.
- Make focused changes and test the affected behavior in-game.
- Preserve save compatibility when changing saved state.
- Update this file only when the implementation status materially changes.
