"""Pydantic models for the generic paper fetcher.

The MCP knows nothing about projects, PostgreSQL, NAS, or final storage paths.
It deals only in identifiers, providers, and short-lived artifacts.
"""
from __future__ import annotations

from enum import Enum
from pydantic import BaseModel, Field


class FetchStatus(str, Enum):
    SUCCESS = "success"
    FAILED = "failed"
    PENDING = "pending"


class FailClass(str, Enum):
    """Failure classification for fetch results."""

    NO_DOI = "no_doi"
    HTTP_401 = "http_401"
    HTTP_403 = "http_403"
    HTTP_404 = "http_404"
    HTTP_429 = "http_429"
    HTTP_5XX = "http_5xx"
    NETWORK_TIMEOUT = "network_timeout"
    PDF_INVALID = "pdf_invalid"
    PDF_TOO_FEW_PAGES = "pdf_too_few_pages"
    PROVIDER_UNAVAILABLE = "provider_unavailable"
    UNKNOWN = "unknown"


class ProviderInfo(BaseModel):
    name: str
    available: bool
    note: str = ""


class ProbeResult(BaseModel):
    identifier: str
    provider: str | None = None
    fetchable: bool
    detail: str = ""


class Artifact(BaseModel):
    """A short-lived downloaded artifact in the staging area.

    The staging area is a temp directory; it is NOT a project asset store.
    The caller is responsible for moving verified artifacts to final storage.
    """

    artifact_id: str
    identifier: str
    provider: str
    temp_path: str
    source: str
    byte_size: int
    sha256: str | None = None
    page_count: int | None = None
    status: FetchStatus
    fail_class: FailClass | None = None
    detail: str = ""
    created_at: str


class VerifyResult(BaseModel):
    artifact_id: str
    exists: bool
    is_pdf: bool
    page_count: int | None = None
    byte_size: int | None = None
    sha256: str | None = None
    valid: bool
    detail: str = ""


class HealthInfo(BaseModel):
    version: str
    status: str = "ok"
    providers: list[ProviderInfo] = Field(default_factory=list)
    staging_dir: str
    elsevier_key_configured: bool = False


class ToolDescription(BaseModel):
    name: str
    available: bool
    note: str = ""
