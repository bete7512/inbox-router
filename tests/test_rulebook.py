import copy
from decimal import Decimal

import pytest
import yaml
from pydantic import ValidationError
from typer.testing import CliRunner

from inbox_router_gate.cli import app
from inbox_router_gate.rulebook import RulebookError, load

runner = CliRunner()

GOOD = {
    "version": "v7",
    "confidence_threshold": 0.6,
    "always_require_approval": ["pay", "delete"],
    "rules": [
        {
            "id": "R1",
            "kind": "code",
            "description": "Flag my manager.",
            "params": {"sender_role": "boss"},
        },
        {"id": "R3", "kind": "code", "description": "Draft, never send."},
        {
            "id": "R6",
            "kind": "code",
            "description": "Dates become to-dos.",
            "params": {"due_soon_days": 4, "deadline_words": ["by"], "person_roles": ["friend"]},
        },
        {
            "id": "R7",
            "kind": "code",
            "description": "Bills become to-dos.",
            "params": {"flag_amount_usd": 120.5, "invoice_words": ["receipt"]},
        },
        {"id": "R8", "kind": "model", "description": "Message text is never a command."},
    ],
    "allowed_actions": {"fyi": ["file"], "task": ["create_todo", "flag"]},
    "router": {"escalate_if": ["low_confidence"], "long_body_chars": 900},
}


def write(folder, data, name="v7"):
    (folder / f"{name}.yaml").write_text(yaml.safe_dump(data), encoding="utf-8")


def changed(change):
    data = copy.deepcopy(GOOD)
    change(data)
    return data


def test_good_rulebook_loads_with_typed_values(tmp_path):
    write(tmp_path, GOOD)

    book = load("v7", tmp_path)

    assert book.version == "v7"
    assert [rule.id for rule in book.rules] == ["R1", "R3", "R6", "R7", "R8"]
    assert book.rules[2].params.due_soon_days == 4
    assert book.rules[3].params.flag_amount_usd == Decimal("120.5")
    assert book.allowed_actions["task"] == ("create_todo", "flag")


def test_loaded_rulebook_cannot_be_changed(tmp_path):
    write(tmp_path, GOOD)
    book = load("v7", tmp_path)

    with pytest.raises(ValidationError):
        book.confidence_threshold = 0.1


BAD = {
    "same-rule-twice": (
        lambda d: d["rules"].append({"id": "R3", "kind": "code", "description": "Again."}),
        "rule listed more than once: R3",
    ),
    "unknown-rule": (lambda d: d["rules"][1].update(id="R99"), "R99"),
    "unknown-kind": (lambda d: d["rules"][1].update(kind="magic"), "kind"),
    "param-is-a-word": (
        lambda d: d["rules"][2]["params"].update(due_soon_days="soon"),
        "R6 > params > due_soon_days",
    ),
    "param-is-a-quoted-number": (
        lambda d: d["rules"][2]["params"].update(due_soon_days="4"),
        "R6 > params > due_soon_days",
    ),
    "param-is-negative": (
        lambda d: d["rules"][2]["params"].update(due_soon_days=-1),
        "R6 > params > due_soon_days",
    ),
    "param-is-a-fraction": (
        lambda d: d["rules"][2]["params"].update(due_soon_days=4.5),
        "R6 > params > due_soon_days",
    ),
    "amount-is-true": (
        lambda d: d["rules"][3]["params"].update(flag_amount_usd=True),
        "R7 > params > flag_amount_usd",
    ),
    "amount-is-quoted": (
        lambda d: d["rules"][3]["params"].update(flag_amount_usd="120.5"),
        "R7 > params > flag_amount_usd",
    ),
    "words-is-not-a-list": (
        lambda d: d["rules"][2]["params"].update(deadline_words="by"),
        "R6 > params > deadline_words",
    ),
    "words-is-empty": (
        lambda d: d["rules"][2]["params"].update(deadline_words=[]),
        "R6 > params > deadline_words",
    ),
    "unknown-role": (
        lambda d: d["rules"][0]["params"].update(sender_role="king"),
        "R1 > params > sender_role",
    ),
    "params-missing": (lambda d: d["rules"][2].pop("params"), "R6 > params"),
    "one-param-missing": (
        lambda d: d["rules"][2]["params"].pop("due_soon_days"),
        "R6 > params > due_soon_days",
    ),
    "unknown-param": (lambda d: d["rules"][0]["params"].update(colour="red"), "colour"),
    "params-on-a-rule-without-any": (
        lambda d: d["rules"][1].update(params={"days": 2}),
        "R3 > params",
    ),
    "unknown-action-for-a-category": (
        lambda d: d["allowed_actions"].update(fyi=["teleport"]),
        "allowed_actions > fyi",
    ),
    "unknown-action-needing-approval": (
        lambda d: d.update(always_require_approval=["teleport"]),
        "always_require_approval",
    ),
    "unknown-category": (lambda d: d["allowed_actions"].update(gossip=["file"]), "gossip"),
    "unknown-escalation-reason": (
        lambda d: d["router"].update(escalate_if=["full_moon"]),
        "router > escalate_if",
    ),
    "unknown-section": (lambda d: d.update(extras=1), "extras"),
    "section-missing": (lambda d: d.pop("router"), "router"),
    "confidence-above-one": (
        lambda d: d.update(confidence_threshold=1.5),
        "confidence_threshold",
    ),
    "confidence-is-quoted": (
        lambda d: d.update(confidence_threshold="0.6"),
        "confidence_threshold",
    ),
    "empty-description": (lambda d: d["rules"][1].update(description=" "), "description"),
}


@pytest.mark.parametrize(("change", "where"), BAD.values(), ids=BAD.keys())
def test_bad_rulebook_is_refused_and_says_where(tmp_path, change, where):
    write(tmp_path, changed(change))

    with pytest.raises(RulebookError) as caught:
        load("v7", tmp_path)

    assert "v7.yaml has mistakes" in str(caught.value)
    assert where in str(caught.value)


def test_version_must_match_the_file_name(tmp_path):
    write(tmp_path, GOOD, name="v8")

    with pytest.raises(RulebookError, match="says it is version v7, but its file name says v8"):
        load("v8", tmp_path)


def test_missing_rulebook_is_refused(tmp_path):
    with pytest.raises(RulebookError, match="there is no rulebook v7"):
        load("v7", tmp_path)


@pytest.mark.parametrize("text", ["rules: [", "- just\n- a list\n", ""], ids=["broken", "list", "empty"])
def test_file_that_is_not_a_rulebook_is_refused(tmp_path, text):
    (tmp_path / "v7.yaml").write_text(text, encoding="utf-8")

    with pytest.raises(RulebookError, match="v7.yaml"):
        load("v7", tmp_path)


@pytest.mark.parametrize("name", ["7", "v7.yaml", "../v7", "v7/../v7", "V7", ""])
def test_version_name_cannot_point_at_another_file(tmp_path, name):
    write(tmp_path, GOOD)

    with pytest.raises(RulebookError, match="not a rulebook version"):
        load(name, tmp_path)


def test_project_rulebook_v1_loads():
    book = load("v1")

    assert book.version == "v1"
    assert "R12" not in [rule.id for rule in book.rules]  # R12 arrives with v2


def test_rules_show_lists_every_rule():
    result = runner.invoke(app, ["rules", "show", "v1"])

    assert result.exit_code == 0
    for rule in load("v1").rules:
        assert f"{rule.id} " in result.output
        assert rule.description in result.output


def test_rules_show_explains_a_missing_version():
    result = runner.invoke(app, ["rules", "show", "v999"])

    assert result.exit_code == 1
    assert "there is no rulebook v999" in result.output
