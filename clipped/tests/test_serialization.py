from datetime import date, datetime, timedelta, timezone
from unittest import TestCase
from uuid import UUID

from clipped.utils.serialization import (
    date_deserialize,
    datetime_deserialize,
    timedelta_deserialize,
    uuid_deserialize,
)


class TestDeserializers(TestCase):
    def test_date_deserialize(self):
        assert date_deserialize("2010-12-12") == date(2010, 12, 12)
        assert date_deserialize(b"2010-12-12") == date(2010, 12, 12)
        assert date_deserialize(1293840000) == date(2011, 1, 1)
        for value in ("2010-13-01", "nope"):
            with self.subTest(value=value), self.assertRaises(ValueError):
                date_deserialize(value)

    def test_datetime_deserialize(self):
        assert datetime_deserialize("2010-12-12T10:20:30.123+02:00") == datetime(
            2010, 12, 12, 10, 20, 30, 123000, tzinfo=timezone(timedelta(hours=2))
        )
        utc = datetime(2011, 1, 1, tzinfo=timezone.utc)
        assert datetime_deserialize(1293840000) == utc
        assert datetime_deserialize(1293840000000) == utc
        assert datetime_deserialize(None) is None
        with self.assertRaises(ValueError):
            datetime_deserialize("nope")

    def test_timedelta_deserialize(self):
        expected = timedelta(days=1, hours=10, minutes=20, seconds=30)
        assert timedelta_deserialize("1 day, 10:20:30") == expected
        assert timedelta_deserialize("P1DT10H20M30S") == expected
        assert timedelta_deserialize("10:20:30") == expected - timedelta(days=1)
        assert timedelta_deserialize(None) is None
        with self.assertRaises(ValueError):
            timedelta_deserialize("nope")

    def test_uuid_deserialize(self):
        value = UUID("12345678-1234-5678-1234-567812345678")
        for raw in (str(value), value.hex, value.bytes, value):
            with self.subTest(raw=raw):
                assert uuid_deserialize(raw) == value
        assert uuid_deserialize(None) is None
        for raw in ("nope", b"short", 12):
            with self.subTest(raw=raw), self.assertRaises(TypeError):
                uuid_deserialize(raw)
