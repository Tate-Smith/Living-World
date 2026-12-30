# Slots 0-8 are the hotbar, 9-38 are the backpack

from dataclasses import dataclass
from game.content.items import ITEMS, get_item, display_name
from game.content.tools import max_durability

HOTBAR_SIZE = 9
BACKPACK_COLUMNS = 10
BACKPACK_ROWS = 3
SLOT_COUNT = HOTBAR_SIZE + BACKPACK_COLUMNS * BACKPACK_ROWS

@dataclass
class ItemStack:
    item_id: str
    amount: int
    durability: int | None = None  # only tools use this

    def __post_init__(self) -> None:
        # A new tool, or one with no saved value, starts at full durability
        if self.durability is None:
            self.durability = max_durability(self.item_id)

    def to_list(self) -> list:
        return [self.item_id, self.amount, self.durability]

def max_stack(item_id: str) -> int:
    item = ITEMS.get(item_id)  # an old save may hold an item that was removed
    return item.max_stack if item else 99

class Inventory:
    def __init__(self) -> None:
        self._slots: list[ItemStack | None] = [None] * SLOT_COUNT
        self._selected: int = 0  # hotbar slot
        self._held: ItemStack | None = None  # stack on the mouse cursor
        self._overflow: list[ItemStack] = []  # didn't fit when loading

    def take_all(self) -> list[ItemStack]:
        # Empties everything, for dropping when you die
        stacks = [s for s in self._slots + [self._held] + self._overflow if s]
        self._slots = [None] * SLOT_COUNT
        self._held, self._overflow = None, []
        return stacks

    # ---------- Adding and removing ----------

    def add(self, item_id: str, amount: int = 1, durability: int | None = None) -> int:
        # Returns how many did NOT fit
        if item_id not in ITEMS:
            get_item(item_id)  # raises a helpful error
        return self._store(item_id, amount, durability)

    def _store(self, item_id: str, amount: int, durability: int | None = None) -> int:
        limit = max_stack(item_id)
        for stack in self._slots:  # 1. top up stacks you already have
            if stack and stack.item_id == item_id and amount > 0:
                moved = max(0, min(amount, limit - stack.amount))
                stack.amount += moved
                amount -= moved
        for i, stack in enumerate(self._slots):  # 2. then empty slots
            if stack is None and amount > 0:
                moved = min(amount, limit)
                self._slots[i] = ItemStack(item_id, moved, durability)
                amount -= moved
        return amount

    def can_fit(self, items: list[tuple[str, int]]) -> bool:
        # Tries it on a copy, so nothing really changes
        trial = Inventory()
        trial._slots = [ItemStack(*s.to_list()) if s else None for s in self._slots]
        return all(trial._store(item_id, amount) == 0 for item_id, amount in items)

    def count(self, item_id: str) -> int:
        return sum(s.amount for s in self._slots if s and s.item_id == item_id)

    def remove(self, item_id: str, amount: int = 1) -> bool:
        # All or nothing
        if amount <= 0 or self.count(item_id) < amount:
            return False
        for i in reversed(range(SLOT_COUNT)):  # backpack first, hotbar last
            stack = self._slots[i]
            if stack and stack.item_id == item_id and amount > 0:
                taken = min(amount, stack.amount)
                stack.amount -= taken
                amount -= taken
                if stack.amount == 0:
                    self._slots[i] = None
        return True

    def craft(self, costs: list[tuple[str, int]], item_id: str, amount: int) -> bool:
        # Works on a copy first, so a full inventory can't eat your ingredients
        trial = Inventory()
        trial._slots = [ItemStack(*s.to_list()) if s else None for s in self._slots]
        if not all(trial.remove(cost, count) for cost, count in costs):
            return False
        if trial._store(item_id, amount):  # something didn't fit
            return False
        self._slots = trial._slots
        return True

    # ---------- Tools ----------

    def wear_selected(self) -> str | None:
        # Uses up 1 durability. Returns a message if the tool broke.
        stack = self.get_selected()
        if stack is None or stack.durability is None:
            return None
        stack.durability -= 1
        if stack.durability > 0:
            return None
        self._slots[self._selected] = None
        return f"Your {display_name(stack.item_id)} broke"

    # ---------- Hotbar ----------

    def get_slot(self, index: int) -> ItemStack | None:
        return self._slots[index]

    def get_selected_index(self) -> int:
        return self._selected

    def get_selected(self) -> ItemStack | None:
        return self._slots[self._selected]

    def select(self, index: int) -> None:
        self._selected = index % HOTBAR_SIZE  # wraps around

    def scroll(self, step: int) -> None:
        self.select(self._selected + step)

    # ---------- Moving with the mouse ----------

    def get_held(self) -> ItemStack | None:
        return self._held

    def left_click(self, index: int, slots: list[ItemStack | None] | None = None) -> None:
        slots = self._slots if slots is None else slots  # a chest passes its own
        slot, held = slots[index], self._held
        # Tools never merge, so clicking one onto another swaps them
        if slot and held and slot.item_id == held.item_id and max_stack(slot.item_id) > 1:
            moved = max(0, min(held.amount, max_stack(slot.item_id) - slot.amount))
            slot.amount += moved
            held.amount -= moved
            if held.amount == 0:
                self._held = None
        else:  # pick up, put down, or swap
            slots[index], self._held = held, slot

    def right_click(self, index: int, slots: list[ItemStack | None] | None = None) -> None:
        slots = self._slots if slots is None else slots
        slot, held = slots[index], self._held
        if held is None:
            if slot:  # take half, rounded up
                half = (slot.amount + 1) // 2
                self._held = ItemStack(slot.item_id, half, slot.durability)
                slot.amount -= half
                if slot.amount == 0:
                    slots[index] = None
            return
        if slot is None:  # put down one
            slots[index] = ItemStack(held.item_id, 1, held.durability)
        elif slot.item_id == held.item_id and slot.amount < max_stack(slot.item_id):
            slot.amount += 1
        else:
            return
        held.amount -= 1
        if held.amount == 0:
            self._held = None

    def return_held(self) -> None:
        # Puts the cursor stack back. Anything that won't fit stays held.
        if self._held:
            left = self._store(self._held.item_id, self._held.amount, self._held.durability)
            self._held = ItemStack(self._held.item_id, left, self._held.durability) if left else None

    # ---------- Dropping ----------

    def take_for_drop(self, whole_stack: bool) -> ItemStack | None:
        # Takes from the cursor stack if there is one, else the selected slot
        source = self._held or self.get_selected()
        if source is None:
            return None
        amount = source.amount if whole_stack else 1
        source.amount -= amount
        if source.amount == 0:
            if source is self._held:
                self._held = None
            else:
                self._slots[self._selected] = None
        return ItemStack(source.item_id, amount, source.durability)

    def take_overflow(self) -> list[ItemStack]:
        overflow, self._overflow = self._overflow, []
        return overflow

    # ---------- Saving ----------

    def get_state(self) -> dict:
        spare = self._overflow + ([self._held] if self._held else [])
        return {
            "slots": [s.to_list() if s else None for s in self._slots],
            "selected": self._selected,
            "overflow": [s.to_list() for s in spare],
        }

    def load_state(self, state: dict) -> None:
        self._slots = [None] * SLOT_COUNT
        self._held, self._overflow = None, []
        if "slots" in state:
            for i, saved in enumerate(state["slots"][:SLOT_COUNT]):
                # Old saves have no durability, which __post_init__ fills in
                self._slots[i] = ItemStack(*saved) if saved else None
            self._selected = state.get("selected", 0)
            extra = state.get("overflow", [])
        else:  # old save: {item ID: amount}
            extra = list(state.items())
        for item_id, amount, *rest in extra:
            durability = rest[0] if rest else None
            left = self._store(item_id, amount, durability)
            if left:
                self._overflow.append(ItemStack(item_id, left, durability))