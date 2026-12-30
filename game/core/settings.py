# Short names for engine values. Tune them in game/config/game.py.

from game.config.game import GAME
from game.config.validate import require

DISPLAY_WIDTH: int = GAME.window.width
DISPLAY_HEIGHT: int = GAME.window.height
GAME_TITLE: str = GAME.window.title
FPS: int = GAME.window.fps
MAX_DT: float = GAME.window.max_dt
SEED: int = GAME.window.seed

# Technical sizes: the art and chunk code depend on these
BLOCK_SIZE: int = 32
CHUNK_SIZE: int = 16
TILE_SIZE: int = BLOCK_SIZE

WORLD_WIDTH: int = GAME.world_size.width
WORLD_HEIGHT: int = GAME.world_size.height
SPAWN_RADIUS: int = GAME.world_size.spawn_radius

require(WORLD_WIDTH % CHUNK_SIZE == 0 and WORLD_HEIGHT % CHUNK_SIZE == 0, "world_size must be a multiple of the chunk size")