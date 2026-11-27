import ast
from typing import Any, Mapping, Union


def resolve_type_expression(expr: str, namespace: Mapping[str, Any]) -> Any:
    """Build a type from a type expression without evaluating it.

    Only names from `namespace`, subscripts, `None`, `a | b`, and quoted names
    (resolved with the same rules) are allowed, plus tuples, lists, and `...`
    as arguments; anything else raises a `ValueError`.
    """
    try:
        tree = ast.parse(expr, mode="eval")
    except SyntaxError as e:
        raise ValueError(f"Invalid type expression `{expr}`") from e
    body = tree.body
    if isinstance(body, (ast.Tuple, ast.List)) or (
        isinstance(body, ast.Constant) and body.value is Ellipsis
    ):
        raise ValueError(f"Type expression `{expr}` is not a type")
    return _resolve(body, expr, namespace)


def _resolve(node: ast.AST, expr: str, namespace: Mapping[str, Any]) -> Any:
    if isinstance(node, ast.Name):
        if node.id not in namespace:
            raise ValueError(f"Unknown type `{node.id}` in type expression `{expr}`")
        return namespace[node.id]
    if isinstance(node, ast.Constant) and (
        node.value is None or node.value is Ellipsis
    ):
        return node.value
    if isinstance(node, ast.Constant) and isinstance(node.value, str):
        return resolve_type_expression(node.value, namespace)
    if isinstance(node, ast.Subscript):
        base = _resolve(node.value, expr, namespace)
        args = _resolve(node.slice, expr, namespace)
        try:
            return base[args]
        except TypeError as e:
            raise ValueError(f"Invalid type expression `{expr}`") from e
    if isinstance(node, ast.Tuple):
        return tuple(_resolve(e, expr, namespace) for e in node.elts)
    if isinstance(node, ast.List):
        return [_resolve(e, expr, namespace) for e in node.elts]
    if isinstance(node, ast.BinOp) and isinstance(node.op, ast.BitOr):
        left = _resolve(node.left, expr, namespace)
        right = _resolve(node.right, expr, namespace)
        try:
            return Union[left, right]
        except TypeError as e:
            raise ValueError(f"Invalid type expression `{expr}`") from e
    raise ValueError(f"Unsupported syntax in type expression `{expr}`")
