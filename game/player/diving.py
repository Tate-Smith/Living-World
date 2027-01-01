# Going under water and coming back up

from game.config.game import GAME
from game.core.settings import BLOCK_SIZE
from game.items.dropped import DroppedItems
from game.player.player import Player
from game.world.layers import SURFACE, UNDERWATER
from game.world.world import World

class Diving:
    def __init__(self, world: World, player: Player, drops: DroppedItems) -> None:
        self._world: World = world
        self._player: Player = player
        self._drops: DroppedItems = drops
        self._held: float = 0.0    # seconds Space has been held to surface
        self._ready: bool = False  # Space must be let go after diving first

    def is_underwater(self) -> bool:
        return self._world.get_layer() == UNDERWATER

    def set_layer(self, layer: str) -> None:
        # Everything that cares which layer you're on changes together
        self._world.set_layer(layer)
        self._drops.set_layer(layer)
        self._held, self._ready = 0.0, False

    def _tile(self) -> tuple[int, int]:
        position = self._player.get_position()
        return int(position.x // BLOCK_SIZE), int(position.y // BLOCK_SIZE)

    def can_dive(self) -> bool:
        if self._world.get_layer() != SURFACE:
            return False
        water = self._world.get_water(*self._tile())
        return water is not None and not water.frozen and water.depth >= GAME.underwater.dive_depth

    def _move_to(self, layer: str) -> None:
        x, y = self._tile()
        self.set_layer(layer)
        # Start on the middle of the tile, so you're never half inside a wall
        self._player.set_position((x + 0.5) * BLOCK_SIZE, (y + 0.5) * BLOCK_SIZE)

    def dive(self) -> str:
        # One press
        if not self.can_dive():
            return "You can only dive into open, deep enough water"
        self._move_to(UNDERWATER)
        return "You dive down"

    def seconds_to_surface(self) -> float:
        config = GAME.underwater
        depth = self._world.get_depth(*self._tile())
        return min(config.surface_max_seconds, config.surface_base_seconds + depth / 100 * config.surface_seconds_per_100m)

    def progress(self) -> float:
        # 0 to 1
        return min(1.0, self._held / self.seconds_to_surface())

    def update(self, dt: float, holding: bool) -> str | None:
        # Call every frame with whether Space is down. Returns a message, or None.
        if not holding:
            self._held, self._ready = 0.0, True
            return None
        if not self.is_underwater() or not self._ready:
            return None
        water = self._world.get_surface_water(*self._tile())
        if water and water.frozen:
            self._held = 0.0
            return "Ice overhead. Find open water"
        self._held += dt
        if self._held < self.seconds_to_surface():
            return None
        self._move_to(SURFACE)
        return "You surface"