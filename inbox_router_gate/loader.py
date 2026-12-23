"""Read inbox items from a JSONL file, one item per line."""

from dataclasses import dataclass, field
from pathlib import Path

from pydantic import ValidationError

from inbox_router_gate.models import Item


@dataclass(frozen=True)
class LineError:
    line: int
    reason: str


@dataclass
class LoadResult:
    items: list[Item] = field(default_factory=list)
    errors: list[LineError] = field(default_factory=list)


def load_items(path: Path) -> LoadResult:
    """Load every valid line. A broken line is recorded and skipped."""
    result = LoadResult()
    # Read bytes, so one line with bad encoding cannot stop the whole file.
    with path.open("rb") as file:
        for number, line in enumerate(file, start=1):
            if not line.strip():
                continue
            try:
                result.items.append(Item.model_validate_json(line))
            except ValidationError as error:
                result.errors.append(LineError(number, _reason(error)))
    return result


def _reason(error: ValidationError) -> str:
    """Say which field is wrong without repeating any of the item's text."""
    reasons = []
    for problem in error.errors(include_input=False, include_url=False, include_context=False):
        if problem["type"] == "json_invalid":
            return "not valid JSON"
        where = problem["loc"][0] if problem["loc"] else "item"
        reasons.append(f"{where}: {problem['msg']}")
    return "; ".join(reasons)
