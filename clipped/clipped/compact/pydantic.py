from functools import wraps

# Callable, List and Optional are unused here: TypeAdapter resolves forward references
# in Python-built types, e.g. List["Optional[int]"], against this module's globals.
from typing import Any, Callable, Dict, List, Optional, Type, TypeVar

from pydantic import (
    AnyUrl,
    BaseModel as _BaseModel,
    ByteSize,
    ConfigDict,
    Field,
    FiniteFloat,
    FutureDate,
    Json,
    NegativeFloat,
    NegativeInt,
    NonNegativeFloat,
    NonNegativeInt,
    NonPositiveFloat,
    NonPositiveInt,
    PastDate,
    PaymentCardNumber,
    PositiveFloat,
    PositiveInt,
    PrivateAttr,
    RootModel,
    SecretBytes,
    SecretStr,
    StrictBool,
    StrictBytes,
    StrictFloat,
    StrictInt,
    StrictStr,
    TypeAdapter,
    ValidationError,
    ValidationInfo,
    constr,
    create_model,
    field_validator,
    model_validator,
    validate_call as _validate_call,
)


T = TypeVar("T")

validation_before = {"mode": "before"}
validation_after = {"mode": "after"}
validation_always = {}

NAME_REGEX = r"^[-a-zA-Z0-9_]+\z"
FULLY_QUALIFIED_NAME_REGEX = r"^[-a-zA-Z0-9_]+(:[-a-zA-Z0-9_.]+)?\z"


class PydanticConfig:
    populate_by_name = True
    validate_assignment = True
    arbitrary_types_allowed = True
    use_enum_values = True
    extra = "forbid"
    ser_json_timedelta = "float"
    protected_namespaces = ()


class PydanticAllowConfig(PydanticConfig):
    extra = "allow"


def parse_obj_as(type_: Type[T], obj: Any) -> T:
    adapter = TypeAdapter(type_)
    return adapter.validate_python(obj)


class BaseModel(_BaseModel):
    def __init__(self, **data):
        if (
            hasattr(self, "_USE_DISCRIMINATOR")
            and hasattr(self, "_IDENTIFIER")
            and self._USE_DISCRIMINATOR
        ):
            data["kind"] = data.pop("kind", self._IDENTIFIER)
        super().__init__(**data)

    def model_dump(self, *args, exclude=None, **kwargs) -> Dict:
        # Custom dump fields are always excluded; obj_to_dict dumps them separately.
        custom = getattr(self, "_CUSTOM_DUMP_FIELDS", None)
        if custom:
            if exclude is None:
                exclude = custom
            elif isinstance(exclude, dict):
                exclude = {**exclude, **{f: True for f in custom}}
            else:
                exclude = set(exclude) | set(custom)
        data = super().model_dump(*args, exclude=exclude, **kwargs)
        if hasattr(self, "_dump_obj"):
            data = self._dump_obj(data)
        return data


def validate_call(func=None, **options):
    def decorate(function):
        validated = None

        @wraps(function)
        def wrapper(*args, **kwargs):
            nonlocal validated
            if validated is None:
                validated = _validate_call(function, **options)
            return validated(*args, **kwargs)

        wrapper.raw_function = function
        return wrapper

    return decorate(func) if func is not None else decorate
