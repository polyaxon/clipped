from typing import Type

from pydantic import GetCoreSchemaHandler
from pydantic_core import core_schema

from clipped.compact.pydantic import AnyUrl


class BaseUrl(AnyUrl):
    allowed_schemes = []
    __slots__ = ()

    @classmethod
    def __get_pydantic_core_schema__(
        cls, source: Type["BaseUrl"], handler: GetCoreSchemaHandler
    ) -> core_schema.CoreSchema:
        def wrap_val(v, h):
            if isinstance(v, source):
                return v
            if isinstance(v, BaseUrl):
                v = str(v)
            core_url = h(v)
            try:
                instance = source.__new__(source)
                instance._url = core_url
            except Exception as _:
                instance = source(v)
            cls._validate(instance)
            return instance

        urls_schema = {}
        if cls.allowed_schemes:
            urls_schema = {"allowed_schemes": cls.allowed_schemes}
        if hasattr(cls, "_constraints"):
            # Pydantic 2.10.0 also returns unset (None) constraints.
            urls_schema.update(
                {
                    k: v
                    for k, v in cls._constraints.defined_constraints.items()
                    if v is not None
                }
            )
        return core_schema.no_info_wrap_validator_function(
            wrap_val,
            schema=core_schema.url_schema(**urls_schema),
            serialization=core_schema.to_string_ser_schema(),
        )
