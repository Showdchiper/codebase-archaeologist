import re
from tree_sitter import Language, Parser
import tree_sitter_javascript as js
import tree_sitter_typescript as ts
from app.parsers.types import Edge, Node, Parsed

FUNCTIONS = {
    "function_declaration",
    "generator_function_declaration",
    "method_definition",
    "arrow_function",
    "function_expression",
}
CLASSES = {"class_declaration", "abstract_class_declaration", "class"}
CONTROL = {
    "if_statement",
    "for_statement",
    "for_in_statement",
    "while_statement",
    "do_statement",
    "try_statement",
    "switch_statement",
}


def parse_javascript(path: str, source: str) -> Parsed:
    """Extract declarations and syntactic references using tree-sitter."""
    grammar = (
        ts.language_tsx()
        if path.endswith(".tsx")
        else (ts.language_typescript() if path.endswith(".ts") else js.language())
    )
    root = Parser(Language(grammar)).parse(source.encode()).root_node
    result = Parsed(nodes=[Node(path, path, path, "Module", len(source.splitlines()))])
    # Error recovery can invent plausible partial declarations. Preserve the file
    # node but do not make dependency claims from an invalid syntax tree.
    if root.has_error:
        return result

    def value(node) -> str:
        return node.text.decode("utf-8", errors="replace") if node else ""

    def binding_names(node) -> set[str]:
        if not node or node.type == "type_annotation":
            return set()
        if node.type in {"identifier", "shorthand_property_identifier_pattern"}:
            return {value(node)}
        return set().union(*(binding_names(c) for c in node.named_children))

    def depth(node, level=0) -> int:
        level += int(node.type in CONTROL)
        return max(
            [
                level,
                *(
                    depth(c, level)
                    for c in node.named_children
                    if c.type not in FUNCTIONS | CLASSES
                ),
            ]
        )

    def walk(node, owner: str, prefix: str) -> None:
        if node.type in FUNCTIONS | CLASSES:
            name = value(node.child_by_field_name("name"))
            if not name and node.parent and node.parent.type == "variable_declarator":
                name = value(node.parent.child_by_field_name("name"))
            if name:
                qual = f"{prefix}.{name}" if prefix else name
                line = node.start_point.row + 1
                ident = f"{path}::{qual}:{line}"
                kind = "Class" if node.type in CLASSES else "Function"
                result.nodes.append(
                    Node(
                        ident,
                        name,
                        path,
                        kind,
                        node.end_point.row - node.start_point.row + 1,
                        depth(node),
                        line,
                    )
                )
                result.edges.append(Edge(owner, ident, "DEFINES"))
                owner, prefix = ident, qual
                if kind == "Function":
                    parameters = node.child_by_field_name("parameters")
                    parameter = node.child_by_field_name("parameter")
                    result.shadowed.setdefault(owner, set()).update(
                        binding_names(parameters or parameter)
                    )
        if node.type == "variable_declarator":
            initializer = node.child_by_field_name("value")
            if not initializer or initializer.type not in FUNCTIONS | CLASSES:
                result.shadowed.setdefault(owner, set()).update(
                    binding_names(node.child_by_field_name("name"))
                )
        if node.type == "import_statement":
            spec = value(node.child_by_field_name("source")).strip("'\"")
            if spec:
                result.imports.append((spec, ""))
                clause = next(
                    (c for c in node.named_children if c.type == "import_clause"), None
                )
                if clause:
                    for child in clause.named_children:
                        if child.type == "identifier":
                            result.aliases[value(child)] = (spec, "default")
                        elif child.type == "namespace_import":
                            name = child.named_children[-1]
                            result.aliases[value(name)] = (spec, "")
                        elif child.type == "named_imports":
                            for item in child.named_children:
                                name = value(item.child_by_field_name("name"))
                                alias = value(item.child_by_field_name("alias")) or name
                                result.aliases[alias] = (spec, name)
        if node.type == "call_expression":
            callee = value(node.child_by_field_name("function"))
            if re.fullmatch(r"[\w$]+(?:\.[\w$]+)*", callee):
                result.calls.append((owner, callee))
            if callee == "require":
                args = node.child_by_field_name("arguments")
                if (
                    args
                    and args.named_children
                    and args.named_children[0].type == "string"
                ):
                    result.imports.append(
                        (value(args.named_children[0]).strip("'\""), "")
                    )
        for child in node.named_children:
            walk(child, owner, prefix)

    try:
        walk(root, path, "")
    except RecursionError:
        return Parsed(nodes=result.nodes[:1])
    return result
