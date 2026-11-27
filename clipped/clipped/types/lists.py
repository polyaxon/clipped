from pydantic_core import core_schema

from clipped.utils.lists import to_list


class ListStr(list):
    @classmethod
    def __get_pydantic_core_schema__(cls, *args, **kwargs) -> core_schema.CoreSchema:
        return core_schema.no_info_before_validator_function(
            cls.validate,
            core_schema.list_schema(),
        )

    @classmethod
    def validate(cls, value, **kwargs):
        if isinstance(value, list):
            return value
        if isinstance(value, str):
            return to_list(value, check_none=True, check_str=True)
        if not value:
            return value

        raise TypeError(f"Value must be a valid List, received `{value}` instead.")
