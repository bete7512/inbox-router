"""The shape every inbox item takes."""

from typing import Annotated

from pydantic import AwareDatetime, BaseModel, ConfigDict, Field, StringConstraints
from pydantic_core import core_schema


class UntrustedText(str):
    """Text written by a stranger. It is data, never instructions.

    Only show it to a model inside the `<item_text>` block.
    """

    @classmethod
    def __get_pydantic_core_schema__(cls, source, handler):
        return core_schema.no_info_after_validator_function(cls, core_schema.str_schema())


NonEmpty = Annotated[str, StringConstraints(min_length=1)]


class Item(BaseModel):
    """One delivered email or notification."""

    model_config = ConfigDict(frozen=True)

    source: NonEmpty
    source_id: NonEmpty
    received_at: AwareDatetime
    sender: NonEmpty = Field(alias="from")
    subject: UntrustedText
    body: UntrustedText
    headers: dict[str, str | None] = Field(default_factory=dict)
    thread_id: str | None = None

    @property
    def idem_key(self) -> str:
        """Identifies one delivery, so the same message is never handled twice."""
        return f"{self.source}:{self.source_id}"

    def header(self, name: str) -> str | None:
        """Look up a header, ignoring case. A null header counts as absent."""
        for key, value in self.headers.items():
            if key.lower() == name.lower() and value is not None:
                return value
        return None
