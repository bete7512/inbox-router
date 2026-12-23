import pytest
from pydantic import ValidationError

from inbox_router_gate.models import Item, UntrustedText


def raw_item(**changes):
    return {
        "source": "email",
        "source_id": "test-1",
        "received_at": "2026-12-21T08:30:00+03:00",
        "from": "sam@shop.example",
        "subject": "Opening hours",
        "body": "We open at ten on Monday.",
        "headers": {},
        "thread_id": "thread-1",
        **changes,
    }


def test_valid_item():
    item = Item.model_validate(raw_item())

    assert item.sender == "sam@shop.example"
    assert item.received_at.utcoffset().total_seconds() == 3 * 3600
    assert isinstance(item.subject, UntrustedText)
    assert isinstance(item.body, UntrustedText)


@pytest.mark.parametrize(
    "field", ["source", "source_id", "received_at", "from", "subject", "body"]
)
def test_missing_field_is_rejected(field):
    raw = raw_item()
    del raw[field]

    with pytest.raises(ValidationError) as error:
        Item.model_validate(raw)

    assert [e["loc"] for e in error.value.errors()] == [(field,)]


def test_time_without_timezone_is_rejected():
    with pytest.raises(ValidationError, match="timezone"):
        Item.model_validate(raw_item(received_at="2026-12-21T08:30:00"))


def test_idem_key_joins_source_and_id():
    assert Item.model_validate(raw_item()).idem_key == "email:test-1"


def test_header_lookup_ignores_case():
    item = Item.model_validate(raw_item(headers={"Reply-To": "desk@shop.example"}))

    assert item.header("reply-to") == "desk@shop.example"


@pytest.mark.parametrize("headers", [{}, {"Reply-To": None}])
def test_missing_or_null_header_is_absent(headers):
    assert Item.model_validate(raw_item(headers=headers)).header("Reply-To") is None


def test_item_survives_json_round_trip():
    item = Item.model_validate(raw_item())

    assert Item.model_validate_json(item.model_dump_json(by_alias=True)) == item
