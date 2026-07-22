"""Fake provider for testing: synthesizes a deterministic PDF.

No network, no DB. Produces a minimal valid multi-page PDF so verify_artifact
and page-count logic can be exercised end-to-end in unit tests.
"""
from __future__ import annotations

import os
import tempfile

from .base import FetchOutcome, Provider
from ..models import FailClass


# minimal valid PDF body with N pages (deterministic content)
_PDF_TEMPLATE = """%PDF-1.4
1 0 obj<</Type/Catalog/Pages 2 0 R>>endobj
2 0 obj<</Type/Pages/Kids[{kids}]>>endobj
{pages}
trailer<</Root 1 0 R>>
%%EOF"""


class FakeProvider:
    name = "fake"

    def __init__(self, fail_for: set[str] | None = None) -> None:
        # identifiers in fail_for simulate a download failure
        self._fail_for = fail_for or set()

    def available(self) -> bool:
        return True

    def probe(self, identifier: str) -> bool:
        return identifier not in self._fail_for

    def fetch(self, identifier: str) -> FetchOutcome:
        if identifier in self._fail_for:
            return FetchOutcome(
                success=False,
                source="fake:demo",
                fail_class=FailClass.HTTP_404,
                detail="simulated miss",
            )
        # synthesize a 3-page PDF
        pages = "\n".join(
            f"{3 + i} 0 obj<</Type/Page/Parent 2 0 R>>endobj" for i in range(3)
        )
        kids = " ".join(f"{3 + i} 0 R" for i in range(3))
        content = _PDF_TEMPLATE.format(kids=kids, pages=pages).encode()
        fd, tmp = tempfile.mkstemp(suffix=".pdf")
        with os.fdopen(fd, "wb") as f:
            f.write(content)
        return FetchOutcome(success=True, temp_path=tmp, source="fake:demo")


# satisfy the Protocol check without runtime metaclass issues
Provider.register(FakeProvider)
