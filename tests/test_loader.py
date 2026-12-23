import json

import pytest
from typer.testing import CliRunner

from inbox_router_gate.cli import app
from inbox_router_gate.loader import load_items

SECRET = "private words from the message"


def line(source_id="test-1", **changes):
    return json.dumps(
        {
            "source": "email",
            "source_id": source_id,
            "received_at": "2026-12-21T08:30:00+03:00",
            "from": "sam@shop.example",
            "subject": "Opening hours",
            "body": SECRET,
            **changes,
        }
    ).encode()


@pytest.fixture
def inbox(tmp_path):
    def write(*lines):
        path = tmp_path / "inbox.jsonl"
        path.write_bytes(b"\n".join(lines) + b"\n")
        return path

    return write


def test_loads_items_in_order(inbox):
    result = load_items(inbox(line("a"), line("b")))

    assert [item.source_id for item in result.items] == ["a", "b"]
    assert result.errors == []


def test_blank_lines_are_skipped_but_still_counted(inbox):
    result = load_items(inbox(line("a"), b"", b"   ", b"{broken"))

    assert len(result.items) == 1
    assert [error.line for error in result.errors] == [4]


@pytest.mark.parametrize(
    "bad",
    [
        b'{"body": "' + SECRET.encode(),
        line().replace(b"private", b"\xff"),
        line(received_at=SECRET),
        line(headers={SECRET: 5}),
        line(source=""),
        b"[]",
    ],
    ids=["cut-off", "bad-encoding", "bad-time", "bad-header", "empty-source", "not-an-object"],
)
def test_broken_line_is_reported_without_its_text(inbox, bad):
    result = load_items(inbox(line("a"), bad, line("b")))

    assert [item.source_id for item in result.items] == ["a", "b"]
    assert [error.line for error in result.errors] == [2]
    assert result.errors[0].reason
    assert "words" not in result.errors[0].reason


def test_dry_run_prints_counts_and_line_numbers(inbox):
    path = inbox(line("a"), b"{broken")

    result = CliRunner().invoke(app, ["ingest", str(path), "--dry-run"])

    assert result.exit_code == 0
    assert "1 items parsed, 1 errors" in result.output
    assert "line 2: not valid JSON" in result.output


def test_ingest_without_dry_run_is_refused(inbox):
    result = CliRunner().invoke(app, ["ingest", str(inbox(line()))])

    assert result.exit_code == 1
    assert "not available yet" in result.output
