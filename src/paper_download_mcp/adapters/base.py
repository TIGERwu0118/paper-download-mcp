"""Provider protocol: the abstraction every download source implements."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol

from ..models import FailClass


@dataclass
class FetchOutcome:
    """Result of a single provider fetch attempt."""

    success: bool
    temp_path: str = ""          # path to downloaded bytes (on success)
    source: str = ""             # e.g. "elsevier:api" / "fake:demo"
    fail_class: FailClass | None = None
    detail: str = ""


class Provider(Protocol):
    """A download source. Implementations must be safe to call: no project
    coupling, no final-path writes."""

    name: str

    def available(self) -> bool: ...

    def probe(self, identifier: str) -> bool:
        """Return whether this provider likely can fetch the identifier."""
        ...

    def fetch(self, identifier: str) -> FetchOutcome:
        """Download to a temp path; return the outcome. Raises are caught upstream."""
        ...
