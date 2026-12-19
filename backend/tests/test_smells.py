from app.smells.detector import detect, components
from app.parsers.types import Edge, Node
from app.core.config import settings


def test_thresholds_and_cycles():
    nodes = [
        Node("a", "a", "a", "Module", fan_in=settings.max_fan + 1),
        Node("b", "b", "b", "Module"),
        Node(
            "f",
            "f",
            "a",
            "Function",
            settings.long_function + 1,
            settings.max_nesting + 1,
        ),
        Node("ok", "ok", "a", "Function", settings.long_function, settings.max_nesting),
    ]
    edges = [Edge("a", "b", "IMPORTS"), Edge("b", "a", "IMPORTS")]
    findings = detect(nodes, edges)
    assert {f["kind"] for f in findings} == {
        "god_module",
        "large_function",
        "deep_nesting",
        "circular_dependency",
    }
    assert not any(f["target"] == "ok" for f in findings)
    assert components({"a"}, [Edge("a", "a", "IMPORTS")]) == [["a"]]
