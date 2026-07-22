"""Generic paper fetcher MCP server.

Six tools, no project/PG/NAS coupling:
  health, list_providers, probe, fetch, verify_artifact, discard_artifact.

The MCP downloads to a short-lived staging area and returns artifact metadata.
Moving artifacts to final storage is the caller's responsibility.
"""
from __future__ import annotations

import json
import os

from mcp.server.fastmcp import FastMCP

from .adapters.base import Provider
from .adapters.elsevier import ElsevierProvider
from .adapters.fake import FakeProvider
from .adapters.oa_publishers import (
    MDPIProvider, FrontiersProvider, PLOSProvider, CopernicusProvider, BMCProvider,
)
from .adapters.springer import SpringerProvider
from .config import Config
from .models import FailClass, HealthInfo, ProviderInfo
from .staging import Staging

mcp_app = FastMCP(
    name="paper-download-mcp",
    instructions=(
        "Generic paper fetcher: probe providers, fetch a paper by DOI/UT into a "
        "short-lived staging area, verify the PDF, and discard. No project, "
        "PostgreSQL, NAS, or final-path handling lives here."
    ),
)

# Staging and providers persist across tool calls within one server process.
_cfg: Config | None = None
_staging: Staging | None = None


def _config() -> Config:
    global _cfg
    if _cfg is None:
        _cfg = Config.from_env()
    return _cfg


def _staging_instance() -> Staging:
    global _staging
    if _staging is None:
        _staging = Staging(_config().staging_dir)
    return _staging


def _build_providers(cfg: Config) -> list[Provider]:
    # Real publishers ordered by DOI-prefix specificity; fake is last-resort.
    providers: list[Provider] = [
        ElsevierProvider(cfg.elsevier_api_key, enabled=cfg.elsevier_enabled),
        MDPIProvider(),
        FrontiersProvider(),
        PLOSProvider(),
        CopernicusProvider(),
        BMCProvider(),
        SpringerProvider(),
        FakeProvider(),  # fallback for tests / unknown identifiers
    ]
    return providers


def _find_provider(providers: list[Provider], identifier: str, hint: str | None):
    # A hint is a hard constraint: if given, only that provider is considered.
    if hint:
        for p in providers:
            if p.name == hint:
                return p
        return None  # explicit hint that matches nothing -> no provider
    # Prefer real providers over the fake fallback.
    real = [p for p in providers if p.name != "fake"]
    for p in real:
        if p.probe(identifier):
            return p
    # Only fall back to fake if nothing else matches.
    for p in providers:
        if p.name == "fake" and p.probe(identifier):
            return p
    return None


@mcp_app.tool()
def paper_download_health() -> str:
    """Report version, staging dir, provider availability.

    Never prints API keys or credentials.
    """
    cfg = _config()
    providers = _build_providers(cfg)
    info = HealthInfo(
        version=cfg.version,
        staging_dir=cfg.staging_dir,
        elsevier_key_configured=cfg.elsevier_key_configured,
        providers=[ProviderInfo(name=p.name, available=p.available()) for p in providers],
    )
    return info.model_dump_json()


@mcp_app.tool()
def paper_download_list_providers() -> str:
    """List available download providers and their status."""
    cfg = _config()
    providers = _build_providers(cfg)
    return json.dumps(
        {"providers": [{"name": p.name, "available": p.available()} for p in providers]},
        ensure_ascii=False,
    )


@mcp_app.tool()
def paper_download_probe(identifier: str, provider_hint: str | None = None) -> str:
    """Probe whether a provider can likely fetch the given identifier.

    Args:
        identifier: DOI (e.g. 10.1016/j.x) or UT.
        provider_hint: If given, only this provider is considered.
    """
    cfg = _config()
    providers = _build_providers(cfg)
    p = _find_provider(providers, identifier, provider_hint)
    if p is None:
        return json.dumps(
            {"identifier": identifier, "provider": None, "fetchable": False,
             "detail": "no provider matched"},
            ensure_ascii=False,
        )
    return json.dumps(
        {"identifier": identifier, "provider": p.name, "fetchable": p.probe(identifier)},
        ensure_ascii=False,
    )


@mcp_app.tool()
def paper_download_fetch(identifier: str, provider_hint: str | None = None) -> str:
    """Fetch a paper into the staging area; return artifact metadata.

    Does NOT accept project, output_dir, year, publisher, or final filename.
    The caller moves the verified artifact to final storage.

    Args:
        identifier: DOI or UT.
        provider_hint: Preferred provider name (hard constraint if given).
    """
    cfg = _config()
    providers = _build_providers(cfg)
    staging = _staging_instance()
    p = _find_provider(providers, identifier, provider_hint)
    if p is None:
        art = staging.record_failure(
            identifier, provider_hint or "none",
            FailClass.PROVIDER_UNAVAILABLE, "no provider matched",
        )
        return art.model_dump_json()
    try:
        outcome = p.fetch(identifier)
    except NotImplementedError as e:
        art = staging.record_failure(identifier, p.name, FailClass.PROVIDER_UNAVAILABLE, str(e))
        return art.model_dump_json()
    except Exception as e:  # noqa: BLE001
        art = staging.record_failure(identifier, p.name, FailClass.UNKNOWN, f"{type(e).__name__}: {e}")
        return art.model_dump_json()
    if outcome.success:
        art = staging.record_success(identifier, p.name, outcome.source, outcome.temp_path)
    else:
        art = staging.record_failure(
            identifier, p.name, outcome.fail_class or FailClass.UNKNOWN, outcome.detail
        )
    return art.model_dump_json()


@mcp_app.tool()
def paper_download_verify_artifact(artifact_id: str) -> str:
    """Verify a staged artifact: existence, PDF validity, page count, hash."""
    staging = _staging_instance()
    art = staging.get(artifact_id)
    if art is None:
        return json.dumps(
            {"artifact_id": artifact_id, "valid": False, "detail": "not found"},
            ensure_ascii=False,
        )
    exists = bool(art.temp_path) and os.path.exists(art.temp_path)
    is_pdf = exists and art.temp_path.endswith(".pdf")
    valid = exists and is_pdf and (art.page_count or 0) > 0
    return json.dumps(
        {
            "artifact_id": artifact_id,
            "exists": exists,
            "is_pdf": is_pdf,
            "page_count": art.page_count,
            "byte_size": art.byte_size if exists else None,
            "sha256": art.sha256,
            "valid": valid,
        },
        ensure_ascii=False,
    )


@mcp_app.tool()
def paper_download_discard_artifact(artifact_id: str) -> str:
    """Remove a staged artifact from the staging area."""
    staging = _staging_instance()
    ok = staging.discard(artifact_id)
    return json.dumps({"artifact_id": artifact_id, "discarded": ok}, ensure_ascii=False)
