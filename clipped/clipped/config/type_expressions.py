import ast
from typing import Any, Callable, Mapping, Tuple, Union


def resolve_type_expression(expr: str, namespace: Mapping[str, Any]) -> Any:
    """Build a type from a type expression without evaluating it.

    Only names from `namespace`, subscripts, `None`, `a | b`, and quoted names
    (resolved with the same rules) are allowed. A list is only allowed as the
    first argument of `Callable`, and `...` only as the first argument of
    `Callable` or the last argument of `Tuple`; anything else raises a
    `ValueError`.
    """
    try:
        tree = ast.parse(expr, mode="eval")
    except SyntaxError as e:
        raise ValueError(f"Invalid type expression `{expr}`") from e
    return _resolve(tree.body, expr, namespace)


def _resolve(node: ast.AST, expr: str, namespace: Mapping[str, Any]) -> Any:
    if isinstance(node, ast.Name):
        if node.id not in namespace:
            raise ValueError(f"Unknown type `{node.id}` in type expression `{expr}`")
        return namespace[node.id]
    if isinstance(node, ast.Constant) and node.value is None:
        return None
    if isinstance(node, ast.Constant) and isinstance(node.value, str):
        return resolve_type_expression(node.value, namespace)
    if isinstance(node, ast.Subscript):
        base = _resolve(node.value, expr, namespace)
        args = _resolve_args(base, node.slice, expr, namespace)
        try:
            return base[args]
        except TypeError as e:
            raise ValueError(f"Invalid type expression `{expr}`") from e
    if isinstance(node, ast.BinOp) and isinstance(node.op, ast.BitOr):
        left = _resolve(node.left, expr, namespace)
        right = _resolve(node.right, expr, namespace)
        try:
            return Union[left, right]
        except TypeError as e:
            raise ValueError(f"Invalid type expression `{expr}`") from e
    raise ValueError(f"Unsupported syntax in type expression `{expr}`")


def _resolve_args(
    base: Any, node: ast.AST, expr: str, namespace: Mapping[str, Any]
) -> Any:
    elts = node.elts if isinstance(node, ast.Tuple) else [node]
    args = []
    for i, elt in enumerate(elts):
        if base is Callable and i == 0 and isinstance(elt, ast.List):
            args.append([_resolve(e, expr, namespace) for e in elt.elts])
        elif _is_ellipsis(elt) and (
            (base is Callable and i == 0)
            or (base in (Tuple, tuple) and 0 < i == len(elts) - 1)
        ):
            args.append(Ellipsis)
        else:
            args.append(_resolve(elt, expr, namespace))
    return tuple(args) if isinstance(node, ast.Tuple) else args[0]


def _is_ellipsis(node: ast.AST) -> bool:
    return isinstance(node, ast.Constant) and node.value is Ellipsis
