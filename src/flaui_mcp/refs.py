"""Element refs, each valid for the snapshot that produced it."""

import re
from typing import Any

from flaui_mcp.errors import StaleRefError

_REF = re.compile(r"^s(\d+)e(\d+)$")


class RefStore:
    """Maps refs such as ``s3e12`` to elements of the latest snapshot only."""

    def __init__(self) -> None:
        """Start with no snapshot taken."""
        self.generation = 0
        self._items: list[Any] = []
        self._by_key: dict[tuple[int, ...], str] = {}

    def new_snapshot(self) -> None:
        """Invalidate every existing ref and start a new generation."""
        self.generation += 1
        self._items = []
        self._by_key = {}

    def add(self, item: Any, key: tuple[int, ...] = ()) -> str:
        """Register an element in the current generation.

        :param item: Object to return for the ref.
        :param key: Identity of the element; the same key keeps its ref.
        :return: The ref.
        """
        if self.generation == 0:
            self.generation = 1
        if key and (ref := self._by_key.get(key)):
            self._items[int(ref.rsplit("e", 1)[1]) - 1] = item
            return ref
        self._items.append(item)
        ref = f"s{self.generation}e{len(self._items)}"
        if key:
            self._by_key[key] = ref
        return ref

    def get(self, ref: str) -> Any:
        """Resolve a ref.

        :param ref: Ref from the latest snapshot or find_element.
        :return: The registered element.
        :raises StaleRefError: If the ref is malformed, old or unknown.
        """
        match = _REF.match(ref)
        if not match:
            raise StaleRefError(f"'{ref}' is not a ref. Refs look like 's1e4'; call snapshot to get them.")
        generation, index = int(match[1]), int(match[2])
        if generation != self.generation:
            raise StaleRefError(f"Ref '{ref}' is stale: a newer snapshot replaced it. Call snapshot again.")
        if not 1 <= index <= len(self._items):
            raise StaleRefError(f"Ref '{ref}' is unknown. Call snapshot again and use a ref from its output.")
        return self._items[index - 1]
