"""Configuration for the generic paper fetcher MCP.

No project, PostgreSQL, NAS, or final-path concepts live here. The MCP only
needs: staging directory, provider availability flags, and the Elsevier key
file path (read at startup, never logged).
"""
from __future__ import annotations

import os
import tempfile
from dataclasses import dataclass


@dataclass(frozen=True)
class Config:
    version: str
    staging_dir: str
    elsevier_key_file: str | None
    elsevier_key_configured: bool
    # provider availability toggles (default off until owner gates open)
    elsevier_enabled: bool
    scansci_enabled: bool

    @property
    def elsevier_api_key(self) -> str | None:
        """Read the key from the 0600 file at call time, never store it.

        Returns None if the file is missing or unreadable. The value is NOT
        retained on the dataclass.
        """
        path = self.elsevier_key_file
        if not path or not os.path.exists(path):
            return None
        try:
            if os.stat(path).st_mode & 0o077:
                # file is more permissive than 0600; refuse for safety
                return None
            with open(path) as f:
                return f.read().strip() or None
        except OSError:
            return None

    @classmethod
    def from_env(cls) -> "Config":
        from . import __version__

        staging = os.environ.get("PAPER_DOWNLOAD_STAGING_DIR") or os.path.join(
            tempfile.gettempdir(), "paper_download_mcp_artifacts"
        )
        key_file = os.environ.get("PAPER_DOWNLOAD_ELSEVIER_API_KEY_FILE")
        key_configured = bool(key_file) and os.path.exists(key_file)
        return cls(
            version=__version__,
            staging_dir=staging,
            elsevier_key_file=key_file,
            elsevier_key_configured=key_configured,
            elsevier_enabled=os.environ.get("PAPER_DOWNLOAD_ELSEVIER_ENABLED", "0") == "1",
            scansci_enabled=os.environ.get("PAPER_DOWNLOAD_SCANSCI_ENABLED", "0") == "1",
        )
