from uuid import UUID

from pydantic_core import core_schema

from clipped.compact.pydantic import StrictStr


class UUIDStr(StrictStr):
    @classmethod
    def __get_pydantic_core_schema__(cls, *args, **kwargs) -> core_schema.CoreSchema:
        return core_schema.no_info_before_validator_function(
            cls.validate,
            core_schema.str_schema(),
        )

    @classmethod
    def validate(cls, value):
        if isinstance(value, str):
            return UUID(value).hex
        if isinstance(value, UUID):
            return value.hex
        if not value:
            return value

        raise TypeError(f"Value must be a valid UUID, received `{value}` instead.")
