import ast
from app.parsers.types import Edge, Node, Parsed

CONTROL = (
    ast.If,
    ast.For,
    ast.AsyncFor,
    ast.While,
    ast.Try,
    ast.With,
    ast.AsyncWith,
    ast.Match,
)


def nesting(node: ast.AST, depth: int = 0) -> int:
    current = depth + int(isinstance(node, CONTROL))
    return max(
        [
            current,
            *(
                nesting(c, current)
                for c in ast.iter_child_nodes(node)
                if not isinstance(
                    c, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)
                )
            ),
        ]
    )


def parse_python(path: str, source: str) -> Parsed:
    """Extract lexical definitions, imports and simple call references."""
    result = Parsed(nodes=[Node(path, path, path, "Module", len(source.splitlines()))])
    try:
        tree = ast.parse(source)
    except (SyntaxError, RecursionError, ValueError):
        return result

    class Visitor(ast.NodeVisitor):
        scopes = [(path, "")]

        def definition(
            self, node: ast.FunctionDef | ast.AsyncFunctionDef | ast.ClassDef
        ) -> None:
            parent, prefix = self.scopes[-1]
            qual = f"{prefix}.{node.name}" if prefix else node.name
            ident = f"{path}::{qual}:{node.lineno}"
            kind = "Class" if isinstance(node, ast.ClassDef) else "Function"
            result.nodes.append(
                Node(
                    ident,
                    node.name,
                    path,
                    kind,
                    (node.end_lineno or node.lineno) - node.lineno + 1,
                    nesting(node),
                    node.lineno,
                )
            )
            result.edges.append(Edge(parent, ident, "DEFINES"))
            self.scopes.append((ident, qual))
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                args = node.args
                names = [
                    a.arg for a in [*args.posonlyargs, *args.args, *args.kwonlyargs]
                ]
                names += [a.arg for a in (args.vararg, args.kwarg) if a]
                result.shadowed.setdefault(ident, set()).update(names)
            self.generic_visit(node)
            self.scopes.pop()

        visit_FunctionDef = definition
        visit_AsyncFunctionDef = definition
        visit_ClassDef = definition

        def visit_Import(self, node: ast.Import) -> None:
            for name in node.names:
                result.imports.append((name.name, ""))
                # An unaliased dotted import binds the root package, not its child.
                bound = name.asname or name.name.split(".")[0]
                spec = name.name if name.asname else name.name.split(".")[0]
                self.alias(bound, (spec, ""))

        def visit_ImportFrom(self, node: ast.ImportFrom) -> None:
            spec = "." * node.level + (node.module or "")
            for name in node.names:
                result.imports.append((spec, name.name))
                self.alias(name.asname or name.name, (spec, name.name))

        def alias(self, name: str, value: tuple[str, str]) -> None:
            scope = self.scopes[-1][0]
            result.scoped_aliases.setdefault(scope, {})[name] = value
            if scope == path:
                result.aliases[name] = value

        def visit_Name(self, node: ast.Name) -> None:
            if isinstance(node.ctx, ast.Store):
                result.shadowed.setdefault(self.scopes[-1][0], set()).add(node.id)

        def visit_Call(self, node: ast.Call) -> None:
            if isinstance(node.func, (ast.Name, ast.Attribute)):
                result.calls.append((self.scopes[-1][0], ast.unparse(node.func)))
            self.generic_visit(node)

    try:
        Visitor().visit(tree)
    except RecursionError:
        return Parsed(nodes=result.nodes[:1])
    return result
