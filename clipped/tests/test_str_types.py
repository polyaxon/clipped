from enum import Enum
from unittest import TestCase

from clipped.compact.pydantic import TypeAdapter, ValidationError
from clipped.types.email import EmailStr
from clipped.types.ref_or_obj import RefField


class _Values(str, Enum):
    EMAIL = "user@example.com"
    REF = "{{ foo }}"


class TestStrTypesInput(TestCase):
    def test_email_str(self):
        adapter = TypeAdapter(EmailStr)
        value = adapter.validate_python(_Values.EMAIL)
        assert value == "user@example.com"
        assert type(value) is str
        for value in (b"user@example.com", 12):
            with self.subTest(value=value):
                with self.assertRaises(ValidationError):
                    adapter.validate_python(value)

    def test_ref_field(self):
        adapter = TypeAdapter(RefField)
        for value in (_Values.REF, b"{{ foo }}"):
            with self.subTest(value=value):
                result = adapter.validate_python(value)
                assert result == "{{ foo }}"
                assert type(result) is str
        with self.assertRaises(ValidationError):
            adapter.validate_python(12)
