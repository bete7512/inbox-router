"""Who a sender is, decided by exact address or exact domain."""

from email.utils import parseaddr
from pathlib import Path
from typing import Annotated, Literal

import yaml
from pydantic import BaseModel, ConfigDict, StringConstraints, model_validator

AddressRole = Literal["boss", "colleague", "friend", "family", "vendor"]
DomainRole = Literal["school"]  # never a personal role: a domain covers many people

Address = Annotated[str, StringConstraints(to_lower=True, pattern=r"^[!-?A-~]+@[A-Za-z0-9.-]+$")]
Domain = Annotated[str, StringConstraints(to_lower=True, pattern=r"^[A-Za-z0-9.-]+$")]


class _Strict(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")


class AddressEntry(_Strict):
    address: Address
    role: AddressRole


class DomainEntry(_Strict):
    domain: Domain
    role: DomainRole


class KnownSenders(_Strict):
    addresses: tuple[AddressEntry, ...] = ()
    domains: tuple[DomainEntry, ...] = ()

    @model_validator(mode="after")
    def _no_repeats(self) -> "KnownSenders":
        names = [e.address for e in self.addresses] + [e.domain for e in self.domains]
        repeated = sorted({name for name in names if names.count(name) > 1})
        if repeated:
            raise ValueError(f"listed more than once: {', '.join(repeated)}")
        return self

    def role_of(self, sender: str) -> AddressRole | DomainRole | None:
        """Return the sender's role, or None when they are unknown."""
        # The display name is chosen by the sender, so only the address counts.
        address = parseaddr(sender)[1]
        # Some non-ASCII letters become ASCII when lowercased, which would let a lookalike match.
        if not address.isascii() or address.count("@") != 1:
            return None
        address = address.lower()
        for entry in self.addresses:
            if entry.address == address:
                return entry.role
        domain = address.partition("@")[2]
        for entry in self.domains:
            if entry.domain == domain:
                return entry.role
        return None


def load_senders(path: Path) -> KnownSenders:
    """Read and check the senders file. A bad file raises an error."""
    return KnownSenders.model_validate(yaml.safe_load(path.read_text(encoding="utf-8")))
