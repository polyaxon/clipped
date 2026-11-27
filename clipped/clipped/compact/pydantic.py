from functools import wraps
from typing import (
    Any,
    Callable as Callable,
    Dict,
    List as List,
    Optional as Optional,
    Type,
    TypeVar,
)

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
    ValidationInfo as ModelField,
    constr,
    create_model,
    field_validator,
    model_validator,
    validate_call as _validate_call,
)
from pydantic.deprecated.parse import Protocol, load_str_bytes
from pydantic.deprecated.tools import NameFactory
from pydantic.v1.datetime_parse import parse_date, parse_datetime, parse_duration
from pydantic.v1.validators import strict_str_validator, uuid_validator


T = TypeVar("T")

validation_before = {"mode": "before"}
validation_after = {"mode": "after"}
validation_always = {}

NAME_REGEX = r"^[-a-zA-Z0-9_]+\z"
FULLY_QUALIFIED_NAME_REGEX = r"^[-a-zA-Z0-9_]+(:[-a-zA-Z0-9_.]+)?\z"


def patter_constr(pattern):
    return constr(pattern=pattern)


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


class PydanticAlwaysConfig(PydanticConfig):
    revalidate_instances = True


def model_rebuild(model, **localns: Any) -> None:
    return model.model_rebuild(force=True, _types_namespace=localns)


class PydanticTypeError(TypeError):
    pass


class PydanticValueError(ValueError):
    pass


def parse_obj_as(type_: Type[T], obj: Any) -> T:
    # String I/O type expressions resolve against this module's globals.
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

    def model_dump(self, *args, **kwargs) -> Dict:
        # Handle custom fields
        exclude_fields = getattr(self, "_CUSTOM_DUMP_FIELDS", None)
        data = super().model_dump(*args, exclude=exclude_fields, **kwargs)
        if hasattr(self, "_dump_obj"):
            data = self._dump_obj(data)
        return data

    def dict(self, *args, **kwargs) -> Dict:
        return self.model_dump(*args, **kwargs)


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
