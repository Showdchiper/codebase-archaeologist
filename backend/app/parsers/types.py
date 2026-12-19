from dataclasses import dataclass, field


@dataclass
class Node:
    id: str
    name: str
    path: str
    kind: str
    lines: int = 0
    nesting: int = 0
    start_line: int = 1
    fan_in: int = 0
    fan_out: int = 0


@dataclass(frozen=True)
class Edge:
    source: str
    target: str
    kind: str


@dataclass
class Parsed:
    nodes: list[Node] = field(default_factory=list)
    edges: list[Edge] = field(default_factory=list)
    imports: list[tuple[str, str]] = field(
        default_factory=list
    )  # spec, imported symbol
    calls: list[tuple[str, str]] = field(default_factory=list)
    aliases: dict[str, tuple[str, str]] = field(default_factory=dict)
    scoped_aliases: dict[str, dict[str, tuple[str, str]]] = field(default_factory=dict)
    shadowed: dict[str, set[str]] = field(default_factory=dict)
