"""MCP server exposing paper-download planning tools.

Stage A ships five read-only tools. Write/network tools (claim_tasks,
record_attempt, run_worker, finalize_reuse) are described by
describe_protocol but not implemented.
"""
from __future__ import annotations

import json
import os

from mcp.server.fastmcp import FastMCP

from .config import Config, is_absolute_output_dir
from .models import ToolDescription
from .planner import plan_batch
from .policy import infer_publisher, plan_output_path
from .repository import LegacyPgPaperRepository, PaperRepository

mcp_app = FastMCP(
    name="paper-download-mcp",
    instructions=(
        "Paper download orchestration: audit WoS projects, plan download "
        "batches, and compute canonical PDF paths from PostgreSQL. Stage A: "
        "read-only planning only; downloads and DB writes are not available."
    ),
)

_IMPLEMENTED = [
    ToolDescription(name="paper_download_health", available=True),
    ToolDescription(name="paper_download_describe_protocol", available=True),
    ToolDescription(name="paper_download_plan_output_path", available=True),
    ToolDescription(name="paper_download_audit_project", available=True),
    ToolDescription(name="paper_download_plan_batch", available=True),
]
_NOT_IMPLEMENTED = [
    ToolDescription(name="paper_download_claim_tasks", available=False, note="stage B"),
    ToolDescription(name="paper_download_record_attempt", available=False, note="stage B"),
    ToolDescription(name="paper_download_run_worker", available=False, note="stage B"),
    ToolDescription(name="paper_download_plan_reuse", available=False, note="stage C"),
    ToolDescription(name="paper_download_finalize_reuse", available=False, note="stage C"),
    ToolDescription(name="paper_download_retry_failed", available=False, note="stage B"),
    ToolDescription(name="paper_download_verify_pdf", available=False, note="stage C"),
]


def _default_repo() -> PaperRepository:
    """Pick the repository for live audits.

    Stage A uses the legacy adapter (reads scalar project column). After the
    stage-B migration this switches to the normalized PgPaperRepository.
    """
    # Explicit override for tests/dev.
    mode = os.environ.get("PAPER_DOWNLOAD_REPO", "legacy")
    if mode == "normalized":
        from .repository import PgPaperRepository
        return PgPaperRepository()
    return LegacyPgPaperRepository()


@mcp_app.tool()
def paper_download_health() -> str:
    """Report server version, config flags, and protection state.

    Returns JSON. Never prints DSN, tokens, or credentials.
    """
    cfg = Config.from_env()
    info = {
        "version": cfg.version,
        "plan_only": cfg.plan_only,
        "dsn_configured": cfg.dsn_configured,
        "webvpn_enabled": cfg.webvpn_enabled,
        "scihub_enabled": cfg.scihub_enabled,
        "tor_enabled": cfg.tor_enabled,
        "status": "ok" if cfg.plan_only else "plan-only-off",
    }
    return json.dumps(info, ensure_ascii=False)


@mcp_app.tool()
def paper_download_describe_protocol() -> str:
    """List implemented and not-yet-implemented tools."""
    return json.dumps(
        {
            "implemented": [t.model_dump() for t in _IMPLEMENTED],
            "not_implemented": [t.model_dump() for t in _NOT_IMPLEMENTED],
            "note": "Network downloads, DB writes, and NAS copies are not available in stage A.",
        },
        ensure_ascii=False,
    )


@mcp_app.tool()
def paper_download_plan_output_path(
    output_dir: str,
    ut: str,
    publication_year: int | None = None,
    publisher: str | None = None,
    doi: str | None = None,
) -> str:
    """Compute the canonical PDF path for a UT.

    Layout: <output_dir>/<year>/<publisher>/WOS_<ut>.pdf
    If publisher is omitted but doi is given, the publisher is inferred from the
    DOI prefix. No directories or files are created.

    Args:
        output_dir: Absolute path to the storage root.
        ut: WoS unique ID (e.g. WOS:000123456700001).
        publication_year: Publication year; unknown-year bucket if absent.
        publisher: Publisher directory name; inferred from doi if absent.
        doi: DOI used to infer publisher when publisher is omitted.
    """
    if not is_absolute_output_dir(output_dir):
        return json.dumps({"error": "output_dir must be a non-empty absolute path without '..'"})
    resolved_publisher = publisher or infer_publisher(doi)
    path = plan_output_path(output_dir, publication_year, resolved_publisher, ut)
    return json.dumps(
        {
            "output_dir": output_dir,
            "relative_path": os.path.relpath(path, output_dir),
            "absolute_path": path,
        },
        ensure_ascii=False,
    )


@mcp_app.tool()
def paper_download_audit_project(project_id: str) -> str:
    """Read-only audit of a project's metadata distribution.

    Returns total count, DOI/OA coverage, and year/publisher/status breakdowns.
    Uses the legacy adapter in stage A (scalar project column).

    Args:
        project_id: Project slug, e.g. heat_environment.
    """
    repo = _default_repo()
    audit = repo.audit_project(project_id)
    return audit.model_dump_json()


@mcp_app.tool()
def paper_download_plan_batch(
    project_id: str,
    output_dir: str,
    year: int | None = None,
    limit: int = 20,
    seed: str = "default",
    dry_run: bool = True,
) -> str:
    """Plan a download batch (read-only; dry_run defaults to True).

    Orders pending candidates by OA first, then DOI presence, applies a
    deterministic seed shuffle, and attaches target paths + suggested channels.
    Same seed + snapshot yields the same candidate order.

    Args:
        project_id: Project slug.
        output_dir: Absolute storage root for canonical paths.
        year: Restrict to a publication year; None groups by year.
        limit: Max candidates returned.
        seed: Reproducibility seed for the shuffle.
        dry_run: Must be True in stage A (no write side effects exist yet).
    """
    if not is_absolute_output_dir(output_dir):
        return json.dumps({"error": "output_dir must be a non-empty absolute path without '..'"})
    repo = _default_repo()
    plan = plan_batch(
        repo, project_id, output_dir,
        year=year, limit=limit, seed=seed, dry_run=dry_run,
    )
    return plan.model_dump_json()
