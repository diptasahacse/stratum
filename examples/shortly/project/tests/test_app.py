from shortly.app import Shortly
import pytest


def test_shorten_and_resolve():  # FR-0001 AC1, FR-0002 AC1
    s = Shortly()
    code = s.shorten("https://example.com/sale")
    assert len(code) == 7 and s.resolve(code) == "https://example.com/sale"


def test_rejects_non_http():  # FR-0001 AC2
    with pytest.raises(ValueError):
        Shortly().shorten("javascript:alert(1)")


def test_unknown_code_is_none():  # FR-0002 AC2
    assert Shortly().resolve("zzzzzzz") is None


def test_uppercase_code_resolves():  # WI-0002 regression: failed before the fix
    s = Shortly()
    code = s.shorten("https://example.com/sale")
    assert s.resolve(code.upper()) == "https://example.com/sale"
