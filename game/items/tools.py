# Numbers for every tool. An upgraded tool is one more line with the same kind.

from dataclasses import dataclass

@dataclass(frozen=True)
class ToolStats:
    kind: str            # "axe", "pickaxe" or "shovel"
    power: int           # damage per swing (bare hands do 1)
    max_durability: int  # successful swings before it breaks

TOOLS: dict[str, ToolStats] = {
    "axe": ToolStats("axe", 3, 60),
    "pickaxe": ToolStats("pickaxe", 1, 80),
    "shovel": ToolStats("shovel", 1, 60),
}

def tool_stats(item_id: str) -> ToolStats | None:
    return TOOLS.get(item_id)

def is_tool(item_id: str) -> bool:
    return item_id in TOOLS

def max_durability(item_id: str) -> int | None:
    stats = TOOLS.get(item_id)
    return stats.max_durability if stats else None