"""Configuration and environment handling for paper-download-mcp.

All access to sensitive values (DSN, credentials) is centralized here.
Nothing is printed by tools; health reports only boolean/flag status.
"""
from __future__ import annotations

import os
from dataclasses import dataclass


@dataclass(frozen=True)
class Config:
    """Runtime configuration resolved from environment.

    ``dsn_configured`` reflects whether a connection string is present; the
    string itself is never exposed by tools.
    """

    plan_only: bool
    dsn_configured: bool
    webvpn_enabled: bool
    scihub_enabled: bool
    tor_enabled: bool
    version: str

    @classmethod
    def from_env(cls) -> "Config":
        from . import __version__

        dsn = os.environ.get("PAPER_DOWNLOAD_DSN") or os.environ.get("DATABASE_URL")
        return cls(
            plan_only=os.environ.get("PAPER_DOWNLOAD_PLAN_ONLY", "1") == "1",
            dsn_configured=bool(dsn),
            webvpn_enabled=os.environ.get("PAPER_DOWNLOAD_WEBVPN", "0") == "1",
            scihub_enabled=os.environ.get("PAPER_DOWNLOAD_SCIHUB", "0") == "1",
            tor_enabled=os.environ.get("PAPER_DOWNLOAD_TOR", "0") == "1",
            version=__version__,
        )


def is_absolute_output_dir(output_dir: str) -> bool:
    """Validate that output_dir is absolute and free of path-traversal fragments.

    Checks the *raw* segments for ``..`` (before normpath collapses them), so a
    path like ``/nas/../etc`` is rejected rather than normalized away.
    """
    if not output_dir or not output_dir.strip():
        return False
    if not os.path.isabs(output_dir):
        return False
    # reject parent-directory traversal in any raw segment
    if any(seg == ".." for seg in output_dir.replace("\\", "/").split("/")):
        return False
    return True
