"""Paper repository abstraction.

Three implementations share one protocol:

* :class:`FakePaperRepository` - in-memory, for unit tests (no DB, no network).
* :class:`LegacyPgPaperRepository` - reads the *current* scalar ``project``
  column; a temporary adapter that serves stage-A live audits only and is
  removed once the normalized schema is migrated.
* :class:`PgPaperRepository` - target implementation against the normalized
  member table (``paper_en_wos_projects``); used after stage-B migration.

Stage A ships Fake + Legacy; Pg is provided so the target query path exists,
but live audits default to Legacy until the schema lands.
"""
from __future__ import annotations

import os
from collections import Counter
from dataclasses import dataclass, field
from typing import Protocol

from .models import (
    ProjectAudit,
    publisher_dist,
    status_dist,
    year_dist,
)
from .policy import infer_publisher


@dataclass
class PaperRow:
    """A minimal row projected from paper_en_wos for planning."""

    ut: str
    doi: str | None = None
    publication_year: int | None = None
    open_access: str | None = None
    project: str = ""            # legacy scalar or member project_id
    download_status: str = "pending"


class PaperRepository(Protocol):
    """Read-only access to paper metadata + per-project task state."""

    def audit_project(self, project_id: str) -> ProjectAudit: ...

    def list_candidates(
        self,
        project_id: str,
        year: int | None = None,
        limit: int | None = None,
    ) -> list[PaperRow]: ...


# --------------------------------------------------------------------------- #
# Fake - unit tests
# --------------------------------------------------------------------------- #
@dataclass
class FakePaperRepository:
    rows: list[PaperRow] = field(default_factory=list)

    def audit_project(self, project_id: str) -> ProjectAudit:
        proj = [r for r in self.rows if r.project == project_id]
        years: Counter = Counter()
        pubs: Counter = Counter()
        statuses: Counter = Counter()
        with_doi = with_oa = 0
        for r in proj:
            years[r.publication_year] += 1
            pubs[infer_publisher(r.doi)] += 1
            statuses[r.download_status] += 1
            if r.doi:
                with_doi += 1
            if r.open_access:
                with_oa += 1
        return ProjectAudit(
            project_id=project_id,
            total=len(proj),
            with_doi=with_doi,
            with_oa=with_oa,
            by_year=year_dist(years),
            by_publisher=publisher_dist(pubs),
            by_status=status_dist(statuses),
        )

    def list_candidates(
        self,
        project_id: str,
        year: int | None = None,
        limit: int | None = None,
    ) -> list[PaperRow]:
        out = [
            r for r in self.rows
            if r.project == project_id
            and r.download_status == "pending"
            and (year is None or r.publication_year == year)
        ]
        if limit is not None:
            out = out[:limit]
        return out


# --------------------------------------------------------------------------- #
# Legacy PostgreSQL - reads scalar project column (stage A only)
# --------------------------------------------------------------------------- #
class LegacyPgPaperRepository:
    """Temporary adapter over the *current* ``project text`` column.

    Removed once the normalized member table is migrated. Queries here must NOT
    enter the target member-table query path.
    """

    def __init__(self, dsn: str | None = None) -> None:
        self._dsn = dsn or os.environ.get("PAPER_DOWNLOAD_DSN") or os.environ.get("DATABASE_URL")

    def _conn(self):
        import psycopg2  # local import: keeps import-time cost off tests

        # Default to local peer auth (dbname only) when no DSN is set.
        return psycopg2.connect(self._dsn) if self._dsn else psycopg2.connect(dbname="rag_sag")

    def audit_project(self, project_id: str) -> ProjectAudit:
        con = self._conn()
        try:
            with con.cursor() as cur:
                cur.execute("SET statement_timeout='5000'")
                cur.execute(
                    """
                    SELECT ut_unique_wos_id, doi, publication_year,
                           open_access_designations, download_status
                    FROM paper_en_wos WHERE project = %s
                    """,
                    (project_id,),
                )
                rows = cur.fetchall()
        finally:
            con.close()
        years: Counter = Counter()
        pubs: Counter = Counter()
        statuses: Counter = Counter()
        with_doi = with_oa = 0
        for ut, doi, yr, oa, st in rows:
            years[yr] += 1
            pubs[infer_publisher(doi)] += 1
            statuses[st or "pending"] += 1
            if doi:
                with_doi += 1
            if oa:
                with_oa += 1
        return ProjectAudit(
            project_id=project_id,
            total=len(rows),
            with_doi=with_doi,
            with_oa=with_oa,
            by_year=year_dist(years),
            by_publisher=publisher_dist(pubs),
            by_status=status_dist(statuses),
            note="legacy adapter: read scalar project column",
        )

    def list_candidates(
        self,
        project_id: str,
        year: int | None = None,
        limit: int | None = None,
    ) -> list[PaperRow]:
        con = self._conn()
        try:
            with con.cursor() as cur:
                cur.execute("SET statement_timeout='5000'")
                cur.execute(
                    """
                    SELECT ut_unique_wos_id, doi, publication_year,
                           open_access_designations
                    FROM paper_en_wos
                    WHERE project = %s
                      AND (download_status IS NULL OR download_status = 'pending')
                      AND (%s IS NULL OR publication_year = %s)
                    ORDER BY ut_unique_wos_id
                    LIMIT %s
                    """,
                    (project_id, year, year, limit or 10000),
                )
                rows = cur.fetchall()
        finally:
            con.close()
        return [
            PaperRow(ut=ut, doi=doi, publication_year=yr, open_access=oa, project=project_id)
            for ut, doi, yr, oa in rows
        ]


# --------------------------------------------------------------------------- #
# Target PostgreSQL - normalized member table (post stage-B migration)
# --------------------------------------------------------------------------- #
class PgPaperRepository:
    """Target implementation against ``paper_en_wos_projects``.

    Active after the stage-B migration creates the member table and drops the
    scalar ``project`` column. Kept here so the target query path is reviewable
    in stage A; not used for live audits until migration completes.
    """

    def __init__(self, dsn: str | None = None) -> None:
        self._dsn = dsn or os.environ.get("PAPER_DOWNLOAD_DSN") or os.environ.get("DATABASE_URL")

    def _conn(self):
        import psycopg2

        return psycopg2.connect(self._dsn) if self._dsn else psycopg2.connect(dbname="rag_sag")

    def audit_project(self, project_id: str) -> ProjectAudit:
        con = self._conn()
        try:
            with con.cursor() as cur:
                cur.execute("SET statement_timeout='5000'")
                cur.execute(
                    """
                    SELECT p.ut_unique_wos_id, p.doi, p.publication_year,
                           p.open_access_designations, m.download_status
                    FROM paper_en_wos_projects m
                    JOIN paper_en_wos p USING (ut_unique_wos_id)
                    WHERE m.project_id = %s
                    """,
                    (project_id,),
                )
                rows = cur.fetchall()
        finally:
            con.close()
        years: Counter = Counter()
        pubs: Counter = Counter()
        statuses: Counter = Counter()
        with_doi = with_oa = 0
        for ut, doi, yr, oa, st in rows:
            years[yr] += 1
            pubs[infer_publisher(doi)] += 1
            statuses[st or "pending"] += 1
            if doi:
                with_doi += 1
            if oa:
                with_oa += 1
        return ProjectAudit(
            project_id=project_id,
            total=len(rows),
            with_doi=with_doi,
            with_oa=with_oa,
            by_year=year_dist(years),
            by_publisher=publisher_dist(pubs),
            by_status=status_dist(statuses),
            note="normalized member table",
        )

    def list_candidates(
        self,
        project_id: str,
        year: int | None = None,
        limit: int | None = None,
    ) -> list[PaperRow]:
        con = self._conn()
        try:
            with con.cursor() as cur:
                cur.execute("SET statement_timeout='5000'")
                cur.execute(
                    """
                    SELECT p.ut_unique_wos_id, p.doi, p.publication_year,
                           p.open_access_designations
                    FROM paper_en_wos_projects m
                    JOIN paper_en_wos p USING (ut_unique_wos_id)
                    WHERE m.project_id = %s
                      AND m.download_status = 'pending'
                      AND (%s IS NULL OR p.publication_year = %s)
                    ORDER BY p.ut_unique_wos_id
                    LIMIT %s
                    """,
                    (project_id, year, year, limit or 10000),
                )
                rows = cur.fetchall()
        finally:
            con.close()
        return [
            PaperRow(ut=ut, doi=doi, publication_year=yr, open_access=oa, project=project_id)
            for ut, doi, yr, oa in rows
        ]
