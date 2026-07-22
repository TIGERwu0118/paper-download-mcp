"""OA publishers: MDPI, Frontiers, PLOS, Copernicus, BMC.

All use cloakbrowser to harvest cookies then download (MDPI uses native browser
download; the rest use cookie+requests). Logic ported from YRB3 scripts, data
source changed to the generic Provider interface (no PG/sqlite coupling).
"""
from __future__ import annotations

import re
from urllib.parse import urljoin

from .base import FetchOutcome, Provider
from .browser import BrowserSession
from ..models import FailClass

# --------------------------------------------------------------------------- #
# MDPI — native browser download
# --------------------------------------------------------------------------- #
_MDPI_BASE = "https://www.mdpi.com"


class MDPIProvider:
    name = "mdpi"
    _prefix = re.compile(r"^10\.3390")

    def __init__(self, sess: BrowserSession | None = None) -> None:
        self._sess = sess

    def _session(self) -> BrowserSession:
        if self._sess is None:
            self._sess = BrowserSession()
        return self._sess

    def available(self) -> bool:
        return True

    def probe(self, identifier: str) -> bool:
        return bool(self._prefix.match(identifier or ""))

    def fetch(self, identifier: str) -> FetchOutcome:
        s = self._session()
        try:
            s.goto_article(identifier)
        except Exception as e:
            return FetchOutcome(success=False, source="mdpi",
                                fail_class=FailClass.UNKNOWN, detail=f"goto failed: {e}")
        try:
            s.page.wait_for_load_state("networkidle", timeout=15000)
        except Exception:
            pass
        html = s.page.content()
        pdf_url = self._extract_pdf_url(html)
        if not pdf_url:
            return FetchOutcome(success=False, source="mdpi",
                                fail_class=FailClass.PDF_INVALID, detail="no PDF link found")
        return s.native_download(pdf_url)

    @staticmethod
    def _extract_pdf_url(html: str) -> str | None:
        m = re.search(r'<a[^>]*UD_ArticlePDF[^>]*href="([^"]+)"', html)
        if m:
            return urljoin(_MDPI_BASE + "/", m.group(1))
        m = re.search(r'href="(/\d{4}-\d{3}[\dX]/\d+/\d+/\d+/pdf[^"]*)"', html)
        if m:
            return urljoin(_MDPI_BASE + "/", m.group(1))
        return None


# --------------------------------------------------------------------------- #
# Frontiers — cookie+requests, /full → /pdf
# --------------------------------------------------------------------------- #
class FrontiersProvider:
    name = "frontiers"
    _prefix = re.compile(r"^10\.3389")

    def __init__(self, sess: BrowserSession | None = None) -> None:
        self._sess = sess

    def _session(self) -> BrowserSession:
        if self._sess is None:
            self._sess = BrowserSession()
        return self._sess

    def available(self) -> bool:
        return True

    def probe(self, identifier: str) -> bool:
        return bool(self._prefix.match(identifier or ""))

    def fetch(self, identifier: str) -> FetchOutcome:
        s = self._session()
        try:
            s.goto_article(identifier)
        except Exception as e:
            return FetchOutcome(success=False, source="frontiers",
                                fail_class=FailClass.UNKNOWN, detail=f"goto failed: {e}")
        try:
            s.page.wait_for_load_state("networkidle", timeout=15000)
        except Exception:
            pass
        final_url = s.page.url
        if "/articles/" not in final_url:
            return FetchOutcome(success=False, source="frontiers",
                                fail_class=FailClass.HTTP_404, detail="not an article page")
        pdf_url = final_url[:-5] + "/pdf" if final_url.endswith("/full") else final_url.rstrip("/") + "/pdf"
        s.refresh_cookies()
        return s.requests_download(pdf_url, referer=final_url)


# --------------------------------------------------------------------------- #
# PLOS — cookie+requests, constructed URL with journal map
# --------------------------------------------------------------------------- #
_PLOS_JOURNAL_MAP = {
    "journal.pone": "plosone", "journal.pbio": "plosbiology",
    "journal.pmed": "plosmedicine", "journal.pgen": "plosgenetics",
    "journal.pcbi": "ploscompbiol", "journal.ppat": "plospathogens",
    "journal.pntd": "plosntds", "journal.pctr": "plosclinicaltrials",
    "journal.pclim": "plosclimate", "journal.pwater": "ploswater",
    "journal.pstr": "plosSustainabilitytransformation",
    "journal.pgph": "plosglobalpublichealth", "journal.pdig": "plosdigitalhealth",
    "journal.pcos": "ploscomplexsystems", "journal.pmental": "plosmentalhealth",
}


class PLOSProvider:
    name = "plos"
    _prefix = re.compile(r"^10\.1371")

    def __init__(self, sess: BrowserSession | None = None) -> None:
        self._sess = sess

    def _session(self) -> BrowserSession:
        if self._sess is None:
            self._sess = BrowserSession()
        return self._sess

    def available(self) -> bool:
        return True

    def probe(self, identifier: str) -> bool:
        return bool(self._prefix.match(identifier or "")) and self._build_pdf_url(identifier) is not None

    @staticmethod
    def _build_pdf_url(doi: str) -> str | None:
        try:
            suffix = doi.split("10.1371/", 1)[1]
            journal_part = suffix.split(".")[0] + "." + suffix.split(".")[1]
        except Exception:
            return None
        jp = _PLOS_JOURNAL_MAP.get(journal_part)
        if not jp:
            return None
        return f"https://journals.plos.org/{jp}/article/file?id={doi}&type=printable"

    def fetch(self, identifier: str) -> FetchOutcome:
        pdf_url = self._build_pdf_url(identifier)
        if not pdf_url:
            return FetchOutcome(success=False, source="plos",
                                fail_class=FailClass.PDF_INVALID, detail="cannot build PDF URL (unknown journal)")
        s = self._session()
        try:
            s.page.goto(f"https://doi.org/{identifier}", wait_until="domcontentloaded", timeout=30000)
        except Exception:
            pass
        s.refresh_cookies("https://journals.plos.org")
        return s.requests_download(pdf_url, referer=f"https://doi.org/{identifier}")


# --------------------------------------------------------------------------- #
# Copernicus — cookie+requests, article dir + doi-suffix.pdf
# --------------------------------------------------------------------------- #
class CopernicusProvider:
    name = "copernicus"
    _prefix = re.compile(r"^10\.5194")

    def __init__(self, sess: BrowserSession | None = None) -> None:
        self._sess = sess

    def _session(self) -> BrowserSession:
        if self._sess is None:
            self._sess = BrowserSession()
        return self._sess

    def available(self) -> bool:
        return True

    def probe(self, identifier: str) -> bool:
        return bool(self._prefix.match(identifier or ""))

    def fetch(self, identifier: str) -> FetchOutcome:
        s = self._session()
        try:
            s.goto_article(identifier)
        except Exception as e:
            return FetchOutcome(success=False, source="copernicus",
                                fail_class=FailClass.UNKNOWN, detail=f"goto failed: {e}")
        try:
            s.page.wait_for_load_state("networkidle", timeout=15000)
        except Exception:
            pass
        article_url = s.page.url
        try:
            fname = identifier.split("10.5194/", 1)[-1]
        except Exception:
            return FetchOutcome(success=False, source="copernicus",
                                fail_class=FailClass.PDF_INVALID, detail="cannot parse DOI")
        pdf_url = article_url.rstrip("/") + "/" + fname + ".pdf"
        s.refresh_cookies()
        return s.requests_download(pdf_url, referer=article_url)


# --------------------------------------------------------------------------- #
# BMC — same structure as Springer (link.springer.com, c-pdf-download__link)
# --------------------------------------------------------------------------- #
_SPRINGER_BASE = "https://link.springer.com"


class BMCProvider:
    name = "bmc"
    _prefix = re.compile(r"^10\.1186")

    def __init__(self, sess: BrowserSession | None = None) -> None:
        self._sess = sess

    def _session(self) -> BrowserSession:
        if self._sess is None:
            self._sess = BrowserSession()
        return self._sess

    def available(self) -> bool:
        return True

    def probe(self, identifier: str) -> bool:
        return bool(self._prefix.match(identifier or ""))

    def fetch(self, identifier: str) -> FetchOutcome:
        s = self._session()
        try:
            s.goto_article(identifier)
        except Exception as e:
            return FetchOutcome(success=False, source="bmc",
                                fail_class=FailClass.UNKNOWN, detail=f"goto failed: {e}")
        try:
            s.page.wait_for_load_state("networkidle", timeout=15000)
        except Exception:
            pass
        btn = s.page.query_selector("a.c-pdf-download__link")
        if not btn:
            return FetchOutcome(success=False, source="bmc",
                                fail_class=FailClass.HTTP_403, detail="no download button (unsubscribed?)")
        href = btn.get_attribute("href")
        if not href:
            return FetchOutcome(success=False, source="bmc",
                                fail_class=FailClass.PDF_INVALID, detail="empty href")
        pdf_url = urljoin(_SPRINGER_BASE + "/", href)
        s.refresh_cookies(_SPRINGER_BASE)
        return s.requests_download(pdf_url, referer=s.page.url)


for _cls in (MDPIProvider, FrontiersProvider, PLOSProvider, CopernicusProvider, BMCProvider):
    Provider.register(_cls)
