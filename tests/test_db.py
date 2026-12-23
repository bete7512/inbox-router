import pytest

from inbox_router_gate import db


@pytest.mark.parametrize("value", [None, ""])
def test_connect_explains_missing_database_url(monkeypatch, value):
    if value is None:
        monkeypatch.delenv("DATABASE_URL", raising=False)
    else:
        monkeypatch.setenv("DATABASE_URL", value)

    with pytest.raises(RuntimeError, match="DATABASE_URL is not set"):
        db.connect()
