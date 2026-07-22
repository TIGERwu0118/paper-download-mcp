"""Pydantic models for requests and results."""
from __future__ import annotations

from collections import Counter
from pydantic import BaseModel, Field


class HealthInfo(BaseModel):
    version: str
    plan_only: bool
    dsn_configured: bool
    webvpn_enabled: bool
    scihub_enabled: bool
    tor_enabled: bool
    status: str = "ok"


class ToolDescription(BaseModel):
    name: str
    available: bool
    note: str = ""


class ProtocolInfo(BaseModel):
    implemented: list[ToolDescription]
    not_implemented: list[ToolDescription]


class YearDist(BaseModel):
    year: int | None
    count: int


class PublisherDist(BaseModel):
    publisher: str
    count: int


class StatusDist(BaseModel):
    status: str
    count: int


class ProjectAudit(BaseModel):
    project_id: str
    total: int
    with_doi: int
    with_oa: int
    by_year: list[YearDist] = Field(default_factory=list)
    by_publisher: list[PublisherDist] = Field(default_factory=list)
    by_status: list[StatusDist] = Field(default_factory=list)
    note: str = ""


class BatchCandidate(BaseModel):
    ut: str
    doi: str | None = None
    publication_year: int | None = None
    is_oa: bool = False
    suggested_channel: str = "unknown"
    target_path: str


class BatchPlan(BaseModel):
    project_id: str
    year: int | None
    seed: str
    dry_run: bool
    total_candidates: int
    excluded: dict[str, int] = Field(default_factory=dict)
    candidates: list[BatchCandidate]


def year_dist(counter: Counter) -> list[YearDist]:
    return [YearDist(year=int(k) if k is not None else None, count=v)
            for k, v in counter.most_common()]


def publisher_dist(counter: Counter) -> list[PublisherDist]:
    return [PublisherDist(publisher=k, count=v) for k, v in counter.most_common()]


def status_dist(counter: Counter) -> list[StatusDist]:
    return [StatusDist(status=k, count=v) for k, v in counter.most_common()]
