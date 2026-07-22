"""Planning logic: batch generation, deterministic seeding, candidate ranking.

The planner is repository-agnostic: it operates on the PaperRepository protocol
and pure functions, so it is fully testable with FakePaperRepository.
"""
from __future__ import annotations

import hashlib

from .models import BatchCandidate, BatchPlan
from .policy import infer_publisher, plan_output_path
from .repository import PaperRepository, PaperRow


def _seeded_shuffle(items: list[PaperRow], seed: str) -> list[PaperRow]:
    """Deterministic shuffle driven by ``seed``.

    Order is stable for a given (seed, snapshot): the sort key is
    ``hash((seed, ut))`` then ``ut`` as a tiebreaker, so identical inputs always
    yield identical output. Keeps DB ordering deterministic (no PG setseed).
    """

    def key(row: PaperRow) -> tuple[int, str]:
        h = hashlib.sha256(f"{seed}|{row.ut}".encode()).digest()
        return (int.from_bytes(h[:8], "big"), row.ut)

    return sorted(items, key=key)


def _rank(rows: list[PaperRow]) -> list[PaperRow]:
    """Rank candidates: OA first, then has-DOI, then UT (deterministic)."""

    return sorted(
        rows,
        key=lambda r: (
            not bool(r.open_access),   # OA first (False < True)
            not bool(r.doi),           # has-DOI next
            r.ut,                      # deterministic tiebreaker
        ),
    )


def suggest_channel(doi: str | None, is_oa: bool) -> str:
    """Suggest a download channel for a candidate (advisory only)."""
    if not doi:
        return "title-resolve"  # no DOI -> needs title->DOI reverse lookup
    publisher = infer_publisher(doi)
    if publisher in {"MDPI", "Frontiers", "PLOS", "Copernicus", "BMC"}:
        return "oa-direct"
    if publisher == "Elsevier":
        return "api:elsevier"
    if publisher in {"Springer", "Wiley", "Wiley-AGU", "Nature", "IOP", "ACS", "Oxford", "RSC"}:
        return "campus-ip"
    if publisher == "Taylor-Francis":
        return "blocked"  # T&F blocks campus IP
    return "probe"


def plan_batch(
    repo: PaperRepository,
    project_id: str,
    output_dir: str,
    year: int | None = None,
    limit: int = 20,
    seed: str = "default",
    dry_run: bool = True,
) -> BatchPlan:
    """Build a stable batch plan.

    Steps:
      1. Fetch pending candidates from the repository (DB does deterministic ORDER BY).
      2. Rank (OA first, DOI, UT).
      3. Seed-shuffle the ranked set for reproducible sampling.
      4. Cap at limit and attach computed target_path + suggested channel.
    """
    excluded: dict[str, int] = {}
    rows = repo.list_candidates(project_id, year=year, limit=None)

    no_doi = [r for r in rows if not r.doi]
    if no_doi:
        excluded["no_doi"] = len(no_doi)

    ranked = _rank(rows)
    shuffled = _seeded_shuffle(ranked, seed) if seed else ranked
    capped = shuffled[:limit]

    candidates = [
        BatchCandidate(
            ut=r.ut,
            doi=r.doi,
            publication_year=r.publication_year,
            is_oa=bool(r.open_access),
            suggested_channel=suggest_channel(r.doi, bool(r.open_access)),
            target_path=plan_output_path(
                output_dir, r.publication_year, infer_publisher(r.doi), r.ut
            ),
        )
        for r in capped
    ]
    return BatchPlan(
        project_id=project_id,
        year=year,
        seed=seed,
        dry_run=dry_run,
        total_candidates=len(candidates),
        excluded=excluded,
        candidates=candidates,
    )
