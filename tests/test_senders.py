from pathlib import Path

import pytest
from pydantic import ValidationError

from inbox_router_gate.senders import KnownSenders, load_senders

SENDERS = KnownSenders.model_validate(
    {
        "addresses": [
            {"address": "Kim@Office.example", "role": "boss"},
            {"address": "bills@power.example", "role": "vendor"},
        ],
        "domains": [{"domain": "college.example", "role": "school"}],
    }
)


@pytest.mark.parametrize(
    ("sender", "role"),
    [
        ("kim@office.example", "boss"),
        ("KIM@OFFICE.EXAMPLE", "boss"),
        ("Kim Lee <kim@office.example>", "boss"),
        ("bills@power.example", "vendor"),
        ("anyone@college.example", "school"),
    ],
)
def test_known_sender(sender, role):
    assert SENDERS.role_of(sender) == role


@pytest.mark.parametrize(
    "sender",
    [
        "stranger@nowhere.example",
        "other@office.example",
        "kim@office-example.example",
        "kim@office.example.evil.example",
        "kim@notoffice.example",
        "xkim@office.example",
        "anyone@mail.college.example",
        "\u212aim@office.example",  # Kelvin sign: lowercases to an ordinary k
        "Kim Lee <kim@evil.example>",
        '"kim@office.example" <kim@evil.example>',
        "kim@office.example <kim@evil.example>",
        "kim@office.example, x@evil.example",
        "Kim Lee",
        "",
    ],
)
def test_unknown_or_lookalike_sender(sender):
    assert SENDERS.role_of(sender) is None


@pytest.mark.parametrize(
    "bad",
    [
        {"addresses": [{"address": "kim@office.example", "role": "king"}]},
        {"addresses": [{"address": "not-an-address", "role": "boss"}]},
        {"domains": [{"domain": "office.example", "role": "boss"}]},
        {"people": []},
        {
            "addresses": [
                {"address": "kim@office.example", "role": "boss"},
                {"address": "KIM@office.example", "role": "vendor"},
            ]
        },
    ],
    ids=["unknown-role", "bad-address", "domain-as-boss", "unknown-section", "listed-twice"],
)
def test_bad_senders_are_refused(bad):
    with pytest.raises(ValidationError):
        KnownSenders.model_validate(bad)


def test_project_senders_file_loads():
    path = Path(__file__).parent.parent / "config" / "senders.yaml"

    assert load_senders(path).role_of("maya@work.example") == "boss"
