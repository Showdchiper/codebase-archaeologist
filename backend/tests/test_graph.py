import pytest
from app.graph.builder import build_graph
from app.graph.store import impact_query
from app.parsers.python import parse_python
from app.parsers.javascript import parse_javascript


def test_relative_import_and_call():
    nodes, edges = build_graph(
        [
            parse_python("pkg/a.py", "from .b import g\ndef f():\n    g()"),
            parse_python("pkg/b.py", "def g():\n    pass"),
        ]
    )
    ids = {n.name: n.id for n in nodes}
    assert any(
        e.source == "pkg/a.py" and e.target == "pkg/b.py" and e.kind == "IMPORTS"
        for e in edges
    )
    assert any(
        e.source == ids["f"] and e.target == ids["g"] and e.kind == "CALLS"
        for e in edges
    )
    assert next(n for n in nodes if n.id == ids["g"]).fan_in == 1


def test_js_resolution():
    nodes, edges = build_graph(
        [
            parse_javascript("a.ts", "import {g} from './b'; function f(){g();}"),
            parse_javascript("b.ts", "export function g(){}"),
        ]
    )
    assert any(e.kind == "CALLS" and e.target.startswith("b.ts::g:") for e in edges)


def test_impact_query_contract():
    query = impact_query(5)
    assert "*1..5" in query and "min(length(p))" in query
    assert "ORDER BY depth ASC,fan_in DESC" in query
    assert "all(n IN nodes(p) WHERE n.repo_id=$repo)" in query
    for depth in (0, 11, "5"):
        with pytest.raises(ValueError):
            impact_query(depth)
