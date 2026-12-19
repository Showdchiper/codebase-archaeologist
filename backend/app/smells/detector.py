from collections import defaultdict
from app.core.config import settings
from app.parsers.types import Edge, Node


def components(vertices: set[str], edges: list[Edge]) -> list[list[str]]:
    """Iterative Kosaraju strongly connected components, including self cycles."""
    adj = defaultdict(set)
    rev = defaultdict(set)
    for e in edges:
        if e.kind == "IMPORTS" and e.source in vertices and e.target in vertices:
            adj[e.source].add(e.target)
            rev[e.target].add(e.source)
    visited = set()
    order = []
    for start in sorted(vertices):
        if start in visited:
            continue
        stack = [(start, False)]
        while stack:
            node, expanded = stack.pop()
            if expanded:
                order.append(node)
            elif node not in visited:
                visited.add(node)
                stack.append((node, True))
                stack.extend((v, False) for v in sorted(adj[node]) if v not in visited)
    visited.clear()
    cycles = []
    for start in reversed(order):
        if start in visited:
            continue
        stack = [start]
        group = []
        visited.add(start)
        while stack:
            node = stack.pop()
            group.append(node)
            for v in rev[node]:
                if v not in visited:
                    visited.add(v)
                    stack.append(v)
        if len(group) > 1 or start in adj[start]:
            cycles.append(sorted(group))
    return sorted(cycles)


def detect(nodes: list[Node], edges: list[Edge]) -> list[dict]:
    findings = []

    def add(kind: str, n: Node, value: int, threshold: int, **detail) -> None:
        findings.append(
            dict(
                kind=kind,
                target=n.id,
                path=n.path,
                value=value,
                threshold=threshold,
                detail=detail,
            )
        )

    for n in nodes:
        if n.kind == "Function" and n.lines > settings.long_function:
            add("large_function", n, n.lines, settings.long_function)
        if n.kind == "Function" and n.nesting > settings.max_nesting:
            add("deep_nesting", n, n.nesting, settings.max_nesting)
        if n.kind == "Module" and max(n.fan_in, n.fan_out) > settings.max_fan:
            add(
                "god_module",
                n,
                max(n.fan_in, n.fan_out),
                settings.max_fan,
                fan_in=n.fan_in,
                fan_out=n.fan_out,
            )
    modules = {n.id: n for n in nodes if n.kind == "Module"}
    for cycle in components(set(modules), edges):
        add("circular_dependency", modules[cycle[0]], len(cycle), 0, modules=cycle)
    return findings
