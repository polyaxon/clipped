from datetime import datetime, timedelta
from typing import Union

from pydantic_core import core_schema

from clipped.compact.pydantic import StrictFloat, StrictInt, StrictStr
from clipped.utils.strings import is_template_ref


class RefField(StrictStr):
    @classmethod
    def __get_pydantic_core_schema__(cls, *args, **kwargs) -> core_schema.CoreSchema:
        return core_schema.no_info_after_validator_function(
            cls.validate,
            core_schema.str_schema(),
        )

    @classmethod
    def validate(cls, value, **kwargs):
        if not isinstance(value, str):
            return value

        if not is_template_ref(value):  # TODO: Fix error message
            raise ValueError(f"Value must be a reference, received `{value}` instead.")
        return value


BoolOrRef = Union[bool, RefField]
IntOrRef = Union[StrictInt, RefField]
StrictFloatOrRef = Union[StrictFloat, RefField]
FloatOrRef = Union[float, RefField]
DatetimeOrRef = Union[datetime, RefField]
TimeDeltaOrRef = Union[timedelta, RefField]
