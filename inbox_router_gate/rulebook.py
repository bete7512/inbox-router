"""Load a rulebook from `rules/` and refuse it if anything in it is wrong."""

import re
from decimal import Decimal
from pathlib import Path
from typing import Annotated, Generic, Literal, TypeVar

import yaml
from pydantic import (
    BaseModel,
    BeforeValidator,
    ConfigDict,
    Field,
    StrictInt,
    StringConstraints,
    ValidationError,
    model_validator,
)

from inbox_router_gate.senders import AddressRole, DomainRole

RULES_DIR = Path(__file__).resolve().parent.parent / "rules"

ActionType = Literal[
    "file",
    "create_todo",
    "flag",
    "draft_reply",
    "ask_me",
    "send_reply",
    "delete",
    "pay",
    "forward_external",
]
Category = Literal[
    "request_needs_reply",
    "task",
    "social",
    "fyi",
    "promotion",
    "delete_request",
    "suspicious",
    "unclear",
]
EscalationReason = Literal["invalid_output", "low_confidence", "high_stakes", "long_or_technical"]
Role = AddressRole | DomainRole


def _number(value: object) -> int | float:
    """Refuse true/false and quoted numbers, which would otherwise be read as numbers."""
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError("must be a number")
    return value


def _amount(value: object) -> Decimal:
    # Go through text, so 499.99 stays exactly 499.99.
    return Decimal(str(_number(value)))


Text = Annotated[str, StringConstraints(strict=True, strip_whitespace=True, min_length=1)]
Words = Annotated[tuple[Text, ...], Field(min_length=1)]
Count = Annotated[StrictInt, Field(ge=0)]
Amount = Annotated[Decimal, BeforeValidator(_amount), Field(ge=0)]
Confidence = Annotated[float, BeforeValidator(_number), Field(ge=0, le=1)]


class _Strict(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")


class BossParams(_Strict):  # R1
    sender_role: Role


class PaymentParams(_Strict):  # R2
    pay_role: Role


class FilingParams(_Strict):  # R5
    folder: Text


class DeadlineParams(_Strict):  # R6
    due_soon_days: Count
    deadline_words: Words
    person_roles: Annotated[tuple[AddressRole, ...], Field(min_length=1)]


class InvoiceParams(_Strict):  # R7
    flag_amount_usd: Amount
    invoice_words: Words


class MergeParams(_Strict):  # R9b
    window_hours: Annotated[StrictInt, Field(gt=0)]


class SecurityParams(_Strict):  # R11
    account_phrases: Words
    urgent_phrases: Words
    money_phrases: Words


class _Rule(_Strict):
    kind: Literal["code", "model"]
    description: Text


class PlainRule(_Rule):
    """A rule with nothing to tune."""

    id: Literal["R3", "R4", "R8", "R9", "R10"]


RuleId = TypeVar("RuleId", bound=str)
Params = TypeVar("Params", bound=BaseModel)


class TunedRule(_Rule, Generic[RuleId, Params]):
    """A rule with settings. Each rule ID accepts only its own settings."""

    id: RuleId
    params: Params


# A rule ID that is not listed here is refused, because no code would follow it.
Rule = Annotated[
    PlainRule
    | TunedRule[Literal["R1"], BossParams]
    | TunedRule[Literal["R2"], PaymentParams]
    | TunedRule[Literal["R5"], FilingParams]
    | TunedRule[Literal["R6"], DeadlineParams]
    | TunedRule[Literal["R7"], InvoiceParams]
    | TunedRule[Literal["R9b"], MergeParams]
    | TunedRule[Literal["R11"], SecurityParams],
    Field(discriminator="id"),
]


class Router(_Strict):
    escalate_if: tuple[EscalationReason, ...]
    long_body_chars: Annotated[StrictInt, Field(gt=0)]


class Rulebook(_Strict):
    version: Annotated[str, StringConstraints(strict=True, pattern=r"^v[0-9]+$")]
    confidence_threshold: Confidence
    always_require_approval: tuple[ActionType, ...]
    rules: tuple[Rule, ...]
    allowed_actions: dict[Category, tuple[ActionType, ...]]
    router: Router

    @model_validator(mode="after")
    def _no_repeated_ids(self) -> "Rulebook":
        ids = [rule.id for rule in self.rules]
        repeated = sorted({rule_id for rule_id in ids if ids.count(rule_id) > 1})
        if repeated:
            raise ValueError(f"rule listed more than once: {', '.join(repeated)}")
        return self


class RulebookError(Exception):
    """The rulebook is missing or has a mistake in it."""


def load(version: str, rules_dir: Path = RULES_DIR) -> Rulebook:
    """Read and check one rulebook version, such as "v1"."""
    # Checked first, so the name can never point outside the rules folder.
    if not re.fullmatch(r"v[0-9]+", version):
        raise RulebookError(f"'{version}' is not a rulebook version. Use a name like v1.")
    path = rules_dir / f"{version}.yaml"
    try:
        data = yaml.safe_load(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        raise RulebookError(f"there is no rulebook {version}: {path} does not exist") from None
    except yaml.YAMLError as error:
        mark = getattr(error, "problem_mark", None)
        where = f" near line {mark.line + 1}" if mark else ""
        raise RulebookError(f"{path.name} is not valid YAML{where}") from error
    try:
        rulebook = Rulebook.model_validate(data)
    except ValidationError as error:
        raise RulebookError(f"{path.name} has mistakes:\n{_problems(error)}") from error
    if rulebook.version != version:
        raise RulebookError(
            f"{path.name} says it is version {rulebook.version}, but its file name says {version}"
        )
    return rulebook


def _problems(error: ValidationError) -> str:
    """One line per mistake, saying where it is in the file."""
    lines = []
    for problem in error.errors(include_input=False, include_url=False, include_context=False):
        # A number is a position in a list. Count from 1, as a person would.
        parts = [f"item {part + 1}" if isinstance(part, int) else part for part in problem["loc"]]
        where = " > ".join(parts) or "rulebook"
        lines.append(f"  {where}: {problem['msg'].removeprefix('Value error, ')}")
    return "\n".join(lines)
