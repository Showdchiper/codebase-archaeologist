from app.parsers.python import parse_python
from app.parsers.javascript import parse_javascript


def test_python_nested_symbols_and_call():
    result = parse_python(
        "a.py",
        "from .b import g\nclass A:\n    def f(self):\n        if True:\n            return g()\n",
    )
    assert [(n.kind, n.name) for n in result.nodes] == [
        ("Module", "a.py"),
        ("Class", "A"),
        ("Function", "f"),
    ]
    assert result.nodes[-1].nesting == 1
    assert result.imports == [(".b", "g")]
    assert result.calls == [(result.nodes[-1].id, "g")]


def test_js_and_ts():
    for path, code in [
        ("a.js", "import {b as call} from './b'; const a = () => call();"),
        (
            "a.ts",
            "import {b as call} from './b'; function a(): number {return call();}",
        ),
    ]:
        result = parse_javascript(path, code)
        assert any(n.name == "a" and n.kind == "Function" for n in result.nodes)
        assert result.aliases["call"] == ("./b", "b")
        assert any(callee == "call" for _, callee in result.calls)


def test_invalid_python():
    result = parse_python("bad.py", "def ?")
    assert len(result.nodes) == 1
