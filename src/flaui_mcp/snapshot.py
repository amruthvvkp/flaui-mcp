"""Pruning and text rendering of an element tree. Pure Python, no desktop needed."""

from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Any

INTERACTIVE = frozenset(
    "Button CheckBox ComboBox DataItem Edit Hyperlink ListItem MenuItem RadioButton Slider Spinner SplitButton "
    "TabItem TreeItem Document".split()
)
_WRAPPERS = frozenset({"Pane", "Group", "Custom"})
_MAX_TEXT = 80


@dataclass
class Node:
    """One element of a fetched tree."""

    control_type: str
    name: str = ""
    automation_id: str = ""
    enabled: bool = True
    offscreen: bool = False
    states: tuple[str, ...] = ()
    element: Any = None
    children: list["Node"] = field(default_factory=list)
    key: tuple[int, ...] = ()


@dataclass(frozen=True)
class SnapshotOptions:
    """What to keep and how much to print."""

    depth: int = 30
    include_offscreen: bool = False
    interactive_only: bool = False
    control_types: tuple[str, ...] = ()
    name_contains: str = ""
    max_elements: int = 300
    max_chars: int = 16000

    def matches(self, node: Node) -> bool:
        """Return whether a node passes the filters."""
        if self.interactive_only and node.control_type not in INTERACTIVE:
            return False
        if self.control_types and node.control_type.lower() not in {t.lower() for t in self.control_types}:
            return False
        if self.name_contains:
            needle = self.name_contains.lower()
            return needle in node.name.lower() or needle in node.automation_id.lower()
        return True


@dataclass
class Rendered:
    """Rendered snapshot text and what was left out."""

    text: str
    shown: int
    omitted: int


def clip(text: str) -> str:
    """Collapse whitespace and shorten long text."""
    text = " ".join(text.split())
    return text if len(text) <= _MAX_TEXT else f"{text[: _MAX_TEXT - 1]}…"


def label(control_type: str, name: str, automation_id: str) -> str:
    """Name an element the way snapshot lines do, e.g. ``Button "Save"``."""
    if name:
        quoted = clip(name).replace('"', "'")
        return f'{control_type} "{quoted}"'
    return f"{control_type} #{clip(automation_id)}" if automation_id else control_type


def label_matches(description: str, control_type: str, name: str, automation_id: str) -> bool:
    """Return whether a description names this element. A name, when there is one, must be given."""

    def normal(text: str) -> str:
        return " ".join(text.replace("'", '"').split()).casefold()

    accepted = [label(control_type, name, automation_id)]
    if name and automation_id:
        accepted.append(f"{accepted[0]} #{clip(automation_id)}")
    return normal(description) in {normal(a) for a in accepted}


def _prune(node: Node, options: SnapshotOptions, level: int) -> list[Node]:
    """Return the nodes that replace ``node`` after pruning (none, itself, or its children)."""
    if node.offscreen and not options.include_offscreen and level > 0:
        return []
    children: list[Node] = []
    if level < options.depth:
        for child in node.children:
            children.extend(_prune(child, options, level + 1))
    # A label that only repeats its parent's name adds nothing.
    children = [
        c for c in children if not (c.control_type == "Text" and c.name == node.name and not c.children and c.name)
    ]
    pruned = Node(
        node.control_type, node.name, node.automation_id, node.enabled, node.offscreen, node.states, node.element,
        children, node.key,
    )  # fmt: skip
    if level == 0:
        return [pruned]
    anonymous = node.control_type in _WRAPPERS and not (node.name or node.automation_id or node.states)
    filtering = bool(options.interactive_only or options.control_types or options.name_contains)
    if filtering:
        if options.matches(node):
            return [pruned]
        return children if anonymous or not children else [pruned]
    return children if anonymous else [pruned]


def _line(node: Node, ref: str | None, level: int) -> str:
    parts = [f"{'  ' * level}- {node.control_type}"]
    if node.name:
        quoted = clip(node.name).replace('"', "'")
        parts.append(f'"{quoted}"')
    if node.automation_id:
        parts.append(f"#{clip(node.automation_id)}")
    if ref is not None:
        parts.append(f"[{ref}]")
    states = list(node.states)
    if not node.enabled:
        states.append("disabled")
    if node.offscreen:
        states.append("offscreen")
    if states:
        parts.append(f"({', '.join(states)})")
    return " ".join(parts)


def _ordered(root: Node, options: SnapshotOptions) -> list[tuple[Node, int]]:
    """Return the pruned tree in reading order with levels."""
    ordered: list[tuple[Node, int]] = []
    stack = [(node, 0) for node in _prune(root, options, 0)]
    while stack:
        node, level = stack.pop()
        ordered.append((node, level))
        stack.extend((child, level + 1) for child in reversed(node.children))
    return ordered


View = dict[tuple[int, ...], str]


def view(root: Node) -> View:
    """Describe every shown element by identity, for comparing two moments."""
    return {node.key: _line(node, None, 0)[2:] for node, _ in _ordered(root, SnapshotOptions()) if node.key}


def changes(
    before: View,
    root: Node,
    add_ref: Callable[[Any, tuple[int, ...]], str],
    max_lines: int = 40,
    max_chars: int = 3000,
) -> str:
    """Describe what differs from ``before``: changed (~), added (+) and removed (-) elements.

    Elements that already had a ref keep it.

    :param before: Earlier :func:`view` of the same window.
    :param root: The tree now.
    :param add_ref: Returns the element's existing ref, or a new one.
    """
    current = [(node, _line(node, None, 0)[2:]) for node, _ in _ordered(root, SnapshotOptions()) if node.key]
    found = [("~", n) for n, line in current if n.key in before and before[n.key] != line]
    found += [("+", n) for n, _ in current if n.key not in before]
    present = {node.key for node, _ in current}
    removed = [line for key, line in before.items() if key not in present]
    total = len(found) + len(removed)
    if not total:
        return "no visible changes"
    lines: list[str] = []
    size = 0
    for mark, item in [*found, *(("-", line) for line in removed)]:
        estimate = len(_line(item, None, 0) if isinstance(item, Node) else item) + 14
        if len(lines) >= max_lines or size + estimate > max_chars:
            lines.append(f"... CUT: {total - len(lines)} more changes. Call snapshot to see the window.")
            break
        if isinstance(item, Node):
            lines.append(f"{mark} {_line(item, add_ref(item.element, item.key), 0)[2:]}")
        else:
            lines.append(f"{mark} {item}")
        size += len(lines[-1]) + 1
    return "\n".join(lines)


def render(root: Node, options: SnapshotOptions, add_ref: Callable[[Any, tuple[int, ...]], str]) -> Rendered:
    """Prune a tree and print it, one element per line.

    Refs are only created for printed elements. Output stops at the element or character cap.

    :param root: Tree to print; always shown.
    :param options: Filters and caps.
    :param add_ref: Registers an element and returns its ref.
    :return: Text plus counts of shown and omitted elements.
    """
    ordered = _ordered(root, options)
    lines: list[str] = []
    size = 0
    for node, level in ordered:
        # 12 characters leave room for the ref, so the cap is checked before one is created.
        estimate = len(_line(node, "", level)) + 12
        if len(lines) >= options.max_elements or size + estimate > options.max_chars:
            break
        line = _line(node, add_ref(node.element, node.key), level)
        lines.append(line)
        size += len(line) + 1
    omitted = len(ordered) - len(lines)
    if omitted:
        lines.append(
            f"... CUT: {omitted} more elements not shown. Narrow with root_ref, depth, control_types, "
            "name_contains or interactive_only."
        )
    return Rendered("\n".join(lines), len(ordered) - omitted, omitted)
