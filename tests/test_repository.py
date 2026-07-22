"""Tests for FakePaperRepository audit logic."""
from paper_download_mcp.repository import FakePaperRepository, PaperRow


def test_audit_counts():
    rows = [
        PaperRow(ut="WOS:1", doi="10.1016/a", publication_year=2025, open_access="gold", project="heat_environment"),
        PaperRow(ut="WOS:2", doi=None, publication_year=2024, open_access=None, project="heat_environment"),
        PaperRow(ut="WOS:3", doi="10.3390/b", publication_year=2025, open_access="green", project="heat_environment"),
    ]
    repo = FakePaperRepository(rows)
    audit = repo.audit_project("heat_environment")
    assert audit.total == 3
    assert audit.with_doi == 2
    assert audit.with_oa == 2
    # year distribution
    yd = {d.year: d.count for d in audit.by_year}
    assert yd == {2025: 2, 2024: 1}
    # publisher distribution
    pd = {d.publisher: d.count for d in audit.by_publisher}
    assert pd["Elsevier"] == 1
    assert pd["MDPI"] == 1
    assert pd["unknown-publisher"] == 1


def test_audit_empty_project():
    repo = FakePaperRepository([])
    audit = repo.audit_project("nonexistent")
    assert audit.total == 0


def test_list_candidates_pending_only():
    rows = [
        PaperRow(ut="WOS:1", doi="10.1/x", publication_year=2025, open_access=None, project="p", download_status="pending"),
        PaperRow(ut="WOS:2", doi="10.1/y", publication_year=2025, open_access=None, project="p", download_status="completed"),
    ]
    repo = FakePaperRepository(rows)
    cands = repo.list_candidates("p")
    assert {c.ut for c in cands} == {"WOS:1"}
