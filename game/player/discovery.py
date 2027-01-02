# What you've found. Nothing shows on the map until you've been close to it.

from game.config.game import GAME
from game.content.sites import SITE_TYPES
from game.core.settings import WORLD_WIDTH, WORLD_HEIGHT
from game.world.sites import Site
from game.world.world import World

CHECK_SECONDS: float = 0.5

class Discoveries:
    def __init__(self, world: World) -> None:
        self._world: World = world
        self._found: dict[str, Site] = {}
        self._wait: float = 0.0

    def update(self, dt: float, x: int, y: int) -> str | None:
        # (x, y) is your tile. Returns a message when you find something.
        self._wait -= dt
        if self._wait > 0:
            return None
        self._wait = CHECK_SECONDS
        reach = GAME.explore.discovery_radius
        for site in self._world.sites_near(x, y, reach):
            if site.key() not in self._found:
                self._found[site.key()] = site
                return f"Discovered: {SITE_TYPES[site.kind].name}"
        return None

    def all(self) -> list[Site]:
        return list(self._found.values())

    def on_layer(self, layer: str) -> list[Site]:
        return [s for s in self._found.values() if SITE_TYPES[s.kind].layer == layer]

    def near(self, x: int, y: int, reach: int) -> list[Site]:
        found: list[Site] = []
        for site in self.on_layer(self._world.get_layer()):
            dx = (site.x - x + WORLD_WIDTH // 2) % WORLD_WIDTH - WORLD_WIDTH // 2
            dy = (site.y - y + WORLD_HEIGHT // 2) % WORLD_HEIGHT - WORLD_HEIGHT // 2
            if max(abs(dx), abs(dy)) <= reach:
                found.append(site)
        return found

    def get_state(self) -> list:
        return [[s.kind, s.x, s.y] for s in self._found.values()]

    def load_state(self, state: list) -> None:
        sites = [Site(kind, x, y) for kind, x, y in state if kind in SITE_TYPES]
        self._found = {site.key(): site for site in sites}