"""Resolve conservative local dependencies and build graph statistics."""

from collections import defaultdict
import posixpath
from pathlib import PurePosixPath

from app.parsers.types import Edge, Node, Parsed


def resolve_module(path: str, spec: str, symbol: str, modules: set[str]) -> str | None:
    if path.endswith(".py"):
        dots = len(spec) - len(spec.lstrip("."))
        if dots:
            base = str(PurePosixPath(path).parent)
            for _ in range(dots - 1):
                base = posixpath.dirname(base)
            stem = posixpath.join(base, spec[dots:].replace(".", "/"))
        else:
            stem = spec.replace(".", "/")
        options = []
        for candidate in [
            posixpath.join(stem, symbol) if symbol and symbol != "*" else stem,
            stem,
        ]:
            options += [
                posixpath.normpath(candidate + ".py"),
                posixpath.normpath(posixpath.join(candidate, "__init__.py")),
            ]
    elif spec.startswith("."):
        stem = posixpath.normpath(posixpath.join(posixpath.dirname(path), spec))
        extensions = [".ts", ".tsx", ".js", ".jsx", ".mjs", ".cjs"]
        options = (
            [stem]
            + [stem + x for x in extensions]
            + [stem + "/index" + x for x in extensions]
        )
    else:
        return None
    return next((option for option in options if option in modules), None)


def build_graph(parsed: list[Parsed]) -> tuple[list[Node], list[Edge]]:
    nodes = {n.id: n for item in parsed for n in item.nodes}
    modules = {n.id for n in nodes.values() if n.kind == "Module"}
    edges = {e for item in parsed for e in item.edges}
    parents = {e.target: e.source for e in edges if e.kind == "DEFINES"}
    children = defaultdict(list)
    for n in nodes.values():
        if n.id in parents:
            children[(parents[n.id], n.name)].append(n.id)

    def scopes(caller: str):
        """Lexical function/module lookup; class methods need an explicit receiver."""
        scope = caller
        while scope:
            if nodes[scope].kind != "Class":
                yield scope
            scope = parents.get(scope)

    def resolve_call(item: Parsed, path: str, caller: str, name: str) -> list[str]:
        parts = name.split(".")
        for scope in scopes(caller):
            if parts[0] in item.shadowed.get(scope, set()):
                return []
            local = children[(scope, parts[0])]
            if local:
                return local if len(parts) == 1 else []
            aliases = item.scoped_aliases.get(scope, {})
            if scope == path:
                aliases = {**item.aliases, **aliases}
            if parts[0] not in aliases:
                continue
            spec, imported = aliases[parts[0]]
            if len(parts) == 1:
                target = resolve_module(path, spec, imported, modules)
                symbol = imported
            elif imported:
                # from pkg import module; module.fn() is supported, but
                # imported_class.method() is not resolved as a free function.
                target = resolve_module(path, spec, imported, modules)
                if not target or PurePosixPath(target).stem != imported:
                    return []
                symbol = parts[-1]
                if len(parts) != 2:
                    return []
            else:
                if len(parts) > 2 and not path.endswith(".py"):
                    return []
                module_spec = ".".join([spec, *parts[1:-1]])
                target = resolve_module(path, module_spec, "", modules)
                symbol = parts[-1]
            # Imported names must be module-level declarations, not nested locals.
            return children[(target, symbol)] if target else []
        return []

    for item in parsed:
        if not item.nodes:
            continue
        path = item.nodes[0].path
        for spec, symbol in item.imports:
            target = resolve_module(path, spec, symbol, modules)
            if target:
                edges.add(Edge(path, target, "IMPORTS"))
        for caller, name in item.calls:
            candidates = resolve_call(item, path, caller, name)
            if len(candidates) == 1:
                target_id = candidates[0]
                edges.add(Edge(caller, target_id, "CALLS"))
                target_path = nodes[target_id].path
                if target_path != path:
                    edges.add(Edge(path, target_path, "IMPORTS"))
    for n in nodes.values():
        n.fan_in = n.fan_out = 0
    for e in edges:
        if e.kind != "DEFINES":
            nodes[e.source].fan_out += 1
            nodes[e.target].fan_in += 1
    return list(nodes.values()), sorted(
        edges, key=lambda e: (e.source, e.target, e.kind)
    )
