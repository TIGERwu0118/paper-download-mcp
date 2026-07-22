"""Springer provider — campus-IP subscription via cloakbrowser cookie + requests.

Journal articles (10.1007/s*) are subscribed; conference papers (10.1007/978-*)
show 'Buy Chapter' and fail. Same structure as BMC (link.springer.com).
"""
from __future__ import annotations

import re
from urllib.parse import urljoin

from .base import FetchOutcome, Provider
from .browser import BrowserSession
from ..models import FailClass

_SPRINGER_BASE = "https://link.springer.com"


class SpringerProvider:
    name = "springer"
    _prefix = re.compile(r"^10\.1007")

    def __init__(self, sess: BrowserSession | None = None) -> None:
        self._sess = sess

    def _session(self) -> BrowserSession:
        if self._sess is None:
            self._sess = BrowserSession()
        return self._sess

    def available(self) -> bool:
        return True

    def probe(self, identifier: str) -> bool:
        # conference papers (978-) are expected to fail
        return bool(self._prefix.match(identifier or ""))

    def fetch(self, identifier: str) -> FetchOutcome:
        s = self._session()
        try:
            s.goto_article(identifier)
        except Exception as e:
            return FetchOutcome(success=False, source="springer",
                                fail_class=FailClass.UNKNOWN, detail=f"goto failed: {e}")
        try:
            s.page.wait_for_load_state("networkidle", timeout=15000)
        except Exception:
            pass
        btn = s.page.query_selector("a.c-pdf-download__link")
        if not btn:
            return FetchOutcome(success=False, source="springer",
                                fail_class=FailClass.HTTP_403,
                                detail="no download button (conference paper / unsubscribed)")
        href = btn.get_attribute("href")
        if not href:
            return FetchOutcome(success=False, source="springer",
                                fail_class=FailClass.PDF_INVALID, detail="empty href")
        pdf_url = urljoin(_SPRINGER_BASE + "/", href)
        s.refresh_cookies(_SPRINGER_BASE)
        return s.requests_download(pdf_url, referer=s.page.url)


Provider.register(SpringerProvider)
