"""Shared cloakbrowser session for providers that need browser automation.

Two download patterns are supported:
- Native download: browser navigates to PDF URL, captures download event.
- Cookie+requests: browser opens article page to harvest cookies, then requests
  downloads the PDF directly (faster, avoids browser download overhead).

Browser is lazy-initialized and shared across providers within one process.
"""
from __future__ import annotations

import time

import requests

from .base import FetchOutcome
from ..models import FailClass

GOTO_TIMEOUT = 30000
REQ_TIMEOUT = 90
_MIN_PDF_BYTES = 20000

_UA = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
    "AppleWebKit/537.36 (KHTML, like Gecko) "
    "Chrome/126.0 Safari/537.36"
)


class BrowserSession:
    """Manages a cloakbrowser context + a requests.Session with harvested cookies."""

    def __init__(self, headed: bool = False) -> None:
        self.headed = headed
        self.browser = None
        self.ctx = None
        self.page = None
        self.session: requests.Session | None = None
        self.referer: str | None = None
        self._opened = False

    def _open(self) -> None:
        import cloakbrowser

        self.browser = cloakbrowser.launch(headless=not self.headed)
        self.ctx = self.browser.new_context()
        self.page = self.ctx.new_page()
        self.session = requests.Session()
        self.session.headers.update({"User-Agent": _UA, "Accept": "application/pdf,*/*"})
        self._opened = True

    def ensure_open(self) -> None:
        if not self._opened:
            self._open()

    def goto_article(self, doi: str, retries: int = 3):
        """Navigate to doi.org/{doi}, return the page (after redirect to article)."""
        self.ensure_open()
        url = f"https://doi.org/{doi}"
        for i in range(retries):
            try:
                self.page.goto(url, wait_until="domcontentloaded", timeout=GOTO_TIMEOUT)
                return self.page
            except Exception:
                if i == retries - 1:
                    raise
                time.sleep(2 * (i + 1))
        return self.page

    def refresh_cookies(self, domain: str | None = None) -> None:
        """Sync browser cookies into the requests session."""
        if not self._opened:
            self._open()
        self.session.cookies.clear()
        cookies = self.ctx.cookies(domain) if domain else self.ctx.cookies()
        for c in cookies:
            self.session.cookies.set(c["name"], c["value"], domain=c.get("domain", "").lstrip("."))
        try:
            self.session.headers["User-Agent"] = self.page.evaluate("() => navigator.userAgent")
        except Exception:
            pass

    def native_download(self, pdf_url: str, timeout_ms: int = 60000) -> FetchOutcome:
        """Trigger browser-native download by navigating to pdf_url.

        Navigation throws 'Download is starting' which is expected; the download
        event is still captured.
        """
        import os
        import tempfile

        self.ensure_open()
        try:
            with self.page.expect_download(timeout=timeout_ms) as di:
                try:
                    self.page.goto(pdf_url)
                except Exception:
                    pass  # 'Download is starting' is expected
            download = di.value
            fd, tmp = tempfile.mkstemp(suffix=".pdf")
            os.close(fd)
            download.save_as(tmp)
            return FetchOutcome(success=True, temp_path=tmp, source="cloakbrowser:native")
        except Exception as e:
            return FetchOutcome(success=False, source="cloakbrowser:native",
                                fail_class=FailClass.UNKNOWN, detail=f"{type(e).__name__}: {e}")

    def requests_download(self, pdf_url: str, referer: str | None = None) -> FetchOutcome:
        """Download PDF via requests using harvested cookies."""
        import os
        import tempfile

        if referer:
            self.session.headers["Referer"] = referer
        try:
            r = self.session.get(pdf_url, timeout=REQ_TIMEOUT, allow_redirects=True)
        except requests.Timeout:
            return FetchOutcome(success=False, source="cloakbrowser:requests",
                                fail_class=FailClass.NETWORK_TIMEOUT, detail="timeout")
        except requests.RequestException as e:
            return FetchOutcome(success=False, source="cloakbrowser:requests",
                                fail_class=FailClass.UNKNOWN, detail=str(e))
        if r.status_code == 404:
            return FetchOutcome(success=False, source="cloakbrowser:requests",
                                fail_class=FailClass.HTTP_404, detail="404")
        if r.status_code == 403:
            return FetchOutcome(success=False, source="cloakbrowser:requests",
                                fail_class=FailClass.HTTP_403, detail="403")
        if r.status_code != 200 or r.content[:4] != b"%PDF":
            return FetchOutcome(success=False, source="cloakbrowser:requests",
                                fail_class=FailClass.PDF_INVALID,
                                detail=f"HTTP {r.status_code} {r.headers.get('Content-Type','')}")
        if len(r.content) < _MIN_PDF_BYTES:
            return FetchOutcome(success=False, source="cloakbrowser:requests",
                                fail_class=FailClass.PDF_INVALID, detail=f"too small ({len(r.content)}B)")
        fd, tmp = tempfile.mkstemp(suffix=".pdf")
        with os.fdopen(fd, "wb") as f:
            f.write(r.content)
        return FetchOutcome(success=True, temp_path=tmp, source="cloakbrowser:requests")

    def close(self) -> None:
        try:
            if self.ctx:
                self.ctx.close()
            if self.browser:
                self.browser.close()
        except Exception:
            pass
        self._opened = False
