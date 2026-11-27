from typing import Any, Callable, Dict, List, Optional, Tuple, Union
from unittest import TestCase

from clipped.config.type_expressions import resolve_type_expression


NAMESPACE = {
    "int": int,
    "str": str,
    "Any": Any,
    "Callable": Callable,
    "Dict": Dict,
    "List": List,
    "Optional": Optional,
    "Tuple": Tuple,
    "tuple": tuple,
}


class TestResolveTypeExpression(TestCase):
    def test_resolves_allowed_expressions(self):
        for expr, expected in (
            ("int", int),
            ("List[int]", List[int]),
            ("Dict[str, List[Optional[int]]]", Dict[str, List[Optional[int]]]),
            ("Callable[[str], int]", Callable[[str], int]),
            ("Optional[None]", Optional[None]),
            ("Tuple[int, ...]", Tuple[int, ...]),
            ("tuple[int, ...]", tuple[int, ...]),
            ("Callable[..., int]", Callable[..., int]),
            ("int | None", Optional[int]),
            ("str | int | None", Union[str, int, None]),
            ("List['int']", List[int]),
            ("Dict['str', List['int']]", Dict[str, List[int]]),
        ):
            with self.subTest(expr=expr):
                assert resolve_type_expression(expr, NAMESPACE) == expected

    def test_rejects_other_expressions(self):
        for expr in (
            "__import__('os')",
            "int.__class__",
            "(lambda: int)()",
            "List['__import__(\"os\")']",
            "List['Unknown']",
            "(int, str)",
            "[int]",
            "...",
            "'(int, str)'",
            "List[[int]]",
            "Optional[[int]]",
            "Dict[str, ...]",
            "Tuple[..., int]",
            "List[1]",
            "Unknown",
            "int[str]",
            "[int] | str",
            "List[",
        ):
            with self.subTest(expr=expr):
                with self.assertRaises(ValueError):
                    resolve_type_expression(expr, NAMESPACE)

    def test_does_not_use_builtins(self):
        with self.assertRaises(ValueError):
            resolve_type_expression("int", {})
