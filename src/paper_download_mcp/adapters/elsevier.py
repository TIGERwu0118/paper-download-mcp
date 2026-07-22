"""Elsevier Article Retrieval API provider.

Downloads via api.elsevier.com/content/article/doi/{DOI} with the X-ELS-APIKey
header and campus-IP institutional authorization. Reuses the YRB3 logic: a
single-page response is treated as an abstract-only failure.
"""
from __future__ import annotations

import os
import re
import subprocess
import tempfile

from .base import FetchOutcome, Provider
from ..models import FailClass

API_BASE = "https://api.elsevier.com/content/article/doi/"
_ELSEVIER_PREFIX = re.compile(r"^10\.1016")
_MIN_PAGES = 2

_HEADERS_BASE = {
    "Accept": "application/pdf",
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/126.0 Safari/537.36"
    ),
}


class ElsevierProvider:
    name = "elsevier"

    def __init__(self, api_key: str | None, enabled: bool = False) -> None:
        self._key = api_key
        self._enabled = enabled

    def available(self) -> bool:
        return self._enabled and bool(self._key)

    def probe(self, identifier: str) -> bool:
        return bool(_ELSEVIER_PREFIX.match(identifier or ""))

    def fetch(self, identifier: str) -> FetchOutcome:
        if not self.available():
            return FetchOutcome(
                success=False,
                source="elsevier:api",
                fail_class=FailClass.PROVIDER_UNAVAILABLE,
                detail="elsevier provider not enabled (key/authorization pending)",
            )
        import requests  # local import: keeps test import light

        doi = identifier.strip()
        headers = {**_HEADERS_BASE, "X-ELS-APIKey": self._key}
        try:
            r = requests.get(API_BASE + doi, headers=headers, timeout=30, allow_redirects=True)
        except requests.Timeout:
            return FetchOutcome(success=False, source="elsevier:api",
                                fail_class=FailClass.NETWORK_TIMEOUT, detail="request timed out")
        except requests.RequestException as e:
            return FetchOutcome(success=False, source="elsevier:api",
                                fail_class=FailClass.UNKNOWN, detail=f"{type(e).__name__}: {e}")

        if r.status_code == 401:
            return FetchOutcome(success=False, source="elsevier:api", fail_class=FailClass.HTTP_401, detail="401")
        if r.status_code == 403:
            return FetchOutcome(success=False, source="elsevier:api", fail_class=FailClass.HTTP_403, detail="403")
        if r.status_code == 404:
            return FetchOutcome(success=False, source="elsevier:api", fail_class=FailClass.HTTP_404, detail="404")
        if r.status_code == 429:
            return FetchOutcome(success=False, source="elsevier:api", fail_class=FailClass.HTTP_429, detail="rate limited")
        if r.status_code >= 500:
            return FetchOutcome(success=False, source="elsevier:api", fail_class=FailClass.HTTP_5XX, detail=str(r.status_code))
        if r.status_code != 200:
            return FetchOutcome(success=False, source="elsevier:api", fail_class=FailClass.UNKNOWN, detail=str(r.status_code))

        content = r.content
        if not content or content[:4] != b"%PDF":
            return FetchOutcome(success=False, source="elsevier:api",
                                fail_class=FailClass.PDF_INVALID, detail="not a PDF response")

        # write to temp, check page count via pdfinfo
        fd, tmp = tempfile.mkstemp(suffix=".pdf")
        with os.fdopen(fd, "wb") as f:
            f.write(content)
        pages = self._page_count(tmp)
        if pages is not None and pages < _MIN_PAGES:
            os.remove(tmp)
            return FetchOutcome(success=False, source="elsevier:api",
                                fail_class=FailClass.PDF_TOO_FEW_PAGES,
                                detail=f"{pages} page(s) — abstract only")
        return FetchOutcome(success=True, temp_path=tmp, source="elsevier:api")

    @staticmethod
    def _page_count(path: str) -> int | None:
        try:
            out = subprocess.run(["pdfinfo", path], capture_output=True, text=True, timeout=15).stdout
            for line in out.splitlines():
                if line.startswith("Pages:"):
                    return int(line.split(":", 1)[1].strip())
        except Exception:
            return None
        return None


Provider.register(ElsevierProvider)
