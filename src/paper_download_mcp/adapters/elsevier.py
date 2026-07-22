"""Elsevier Article Retrieval API provider (stub for stage refactor).

The real HTTP path is gated behind owner authorization. This module defines the
structure so the wiring exists; actual network calls are added once the key file
and network access are approved.
"""
from __future__ import annotations

import os
import re

from .base import FetchOutcome, Provider
from ..models import FailClass


_DOI_RE = re.compile(r"^10\.")
_ELSEVIER_PREFIX = re.compile(r"^10\.1016")


class ElsevierProvider:
    name = "elsevier"

    def __init__(self, api_key: str | None, enabled: bool = False) -> None:
        self._key = api_key
        self._enabled = enabled

    def available(self) -> bool:
        return self._enabled and bool(self._key)

    def probe(self, identifier: str) -> bool:
        # Elsevier covers 10.1016 DOIs
        return bool(_ELSEVIER_PREFIX.match(identifier or ""))

    def fetch(self, identifier: str) -> FetchOutcome:
        # Not yet authorized to make real requests.
        if not self.available():
            return FetchOutcome(
                success=False,
                source="elsevier:api",
                fail_class=FailClass.PROVIDER_UNAVAILABLE,
                detail="elsevier provider not enabled (key/authorization pending)",
            )
        # Real implementation (GET api.elsevier.com/content/article/doi/{doi},
        # pdfinfo page check, 1-page=failed) lands here once owner opens the gate.
        raise NotImplementedError("elsevier fetch awaits owner authorization")


Provider.register(ElsevierProvider)
