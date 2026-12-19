"""Hand-labelled, non-executed miniature repositories: exact dependency assertions."""

import json
from pathlib import Path

import pytest

from app.graph.builder import build_graph, resolve_module
from app.parsers.python import parse_python
from app.parsers.javascript import parse_javascript
from app.parsers.types import Parsed

CASES = json.loads((Path(__file__).parent / "fixtures/accuracy/cases.json").read_text())


@pytest.mark.parametrize("case", CASES, ids=lambda case: case["name"])
def test_golden_dependencies(case):
    parsed = [
        (parse_python if path.endswith(".py") else parse_javascript)(path, code)
        for path, code in case["files"].items()
    ]
    nodes, edges = build_graph(parsed)
    ids = {node.id for node in nodes}
    assert all(edge.source in ids and edge.target in ids for edge in edges)

    def canonical(ident):
        return ident.rsplit(":", 1)[0] if "::" in ident else ident

    actual = {
        (e.kind, canonical(e.source), canonical(e.target))
        for e in edges
        if e.kind != "DEFINES"
    }
    expected = {tuple(edge) for edge in case["edges"]}
    assert actual == expected, {
        "unexpected": actual - expected,
        "missing": expected - actual,
    }


def test_empty_parser_result_is_safe():
    assert build_graph([Parsed()]) == ([], [])


def test_parent_relative_and_directory_index_resolution():
    assert (
        resolve_module("pkg/sub/a.py", "..worker", "run", {"pkg/worker.py"})
        == "pkg/worker.py"
    )
    assert (
        resolve_module("src/a.ts", "./lib", "run", {"src/lib/index.ts"})
        == "src/lib/index.ts"
    )
    assert resolve_module("src/a.ts", "external", "run", {"external.ts"}) is None


def test_python_assignment_shadow_does_not_invent_call():
    result = parse_python(
        "a.py", "def run(): pass\ndef caller():\n run = factory()\n run()"
    )
    _, edges = build_graph([result])
    assert not any(e.kind == "CALLS" for e in edges)


def test_class_method_is_not_visible_as_free_function():
    result = parse_python(
        "a.py", "class A:\n def run(self): pass\ndef outside(): run()"
    )
    _, edges = build_graph([result])
    assert not any(e.kind == "CALLS" for e in edges)
