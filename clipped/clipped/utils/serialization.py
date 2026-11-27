# ruff: noqa: E731
from typing import Any
from uuid import UUID

from clipped._vendor.datetime_parse import parse_date, parse_datetime, parse_duration


date_serialize = lambda x: x.isoformat()
date_deserialize = lambda x: parse_date(x)

datetime_serialize = lambda x: x.isoformat() if x else x
datetime_deserialize = lambda x: parse_datetime(x) if x else x

timedelta_serialize = lambda x: x.total_seconds() if x else x
timedelta_deserialize = lambda x: parse_duration(x) if x else x


def _parse_uuid(value: Any) -> UUID:
    try:
        if isinstance(value, str):
            value = UUID(value)
        elif isinstance(value, (bytes, bytearray)):
            try:
                value = UUID(value.decode())
            except ValueError:
                # 16 raw bytes in big-endian order fail the decode above
                value = UUID(bytes=value)
    except ValueError:
        raise TypeError("value is not a valid uuid")
    if not isinstance(value, UUID):
        raise TypeError("value is not a valid uuid")
    return value


uuid_serialize = lambda x: x.hex if x else x
uuid_deserialize = lambda x: _parse_uuid(x) if x else x
