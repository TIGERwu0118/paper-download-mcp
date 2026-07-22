"""Tests for planner: ranking, seed stability, batch construction."""
from paper_download_mcp.planner import plan_batch, suggest_channel
from paper_download_mcp.repository import FakePaperRepository, PaperRow


def _rows():
    return [
        PaperRow(ut="WOS:A", doi="10.1016/x", publication_year=2025, open_access="gold", project="heat_environment"),
        PaperRow(ut="WOS:B", doi=None, publication_year=2025, open_access=None, project="heat_environment"),
        PaperRow(ut="WOS:C", doi="10.3390/y", publication_year=2024, open_access=None, project="heat_environment"),
        PaperRow(ut="WOS:D", doi="10.1007/z", publication_year=2025, open_access="green", project="heat_environment"),
        PaperRow(ut="WOS:E", doi="10.1080/b", publication_year=2025, open_access=None, project="other_project"),
    ]


class TestPlanBatch:
    def test_only_target_project(self):
        repo = FakePaperRepository(_rows())
        plan = plan_batch(repo, "heat_environment", "/nas", limit=10)
        uts = {c.ut for c in plan.candidates}
        assert uts == {"WOS:A", "WOS:B", "WOS:C", "WOS:D"}
        assert "WOS:E" not in uts

    def test_year_filter(self):
        repo = FakePaperRepository(_rows())
        plan = plan_batch(repo, "heat_environment", "/nas", year=2025, limit=10)
        assert {c.ut for c in plan.candidates} == {"WOS:A", "WOS:B", "WOS:D"}

    def test_limit(self):
        repo = FakePaperRepository(_rows())
        plan = plan_batch(repo, "heat_environment", "/nas", limit=2)
        assert len(plan.candidates) == 2

    def test_excluded_counts_no_doi(self):
        repo = FakePaperRepository(_rows())
        plan = plan_batch(repo, "heat_environment", "/nas", limit=10)
        assert plan.excluded.get("no_doi") == 1  # WOS:B

    def test_dry_run_default(self):
        repo = FakePaperRepository(_rows())
        plan = plan_batch(repo, "heat_environment", "/nas")
        assert plan.dry_run is True

    def test_target_path_format(self):
        repo = FakePaperRepository(_rows())
        plan = plan_batch(repo, "heat_environment", "/nas", year=2025, limit=1, seed="s1")
        c = plan.candidates[0]
        assert c.target_path.startswith("/nas/2025/")
        assert c.target_path.endswith(".pdf")


class TestSeedStability:
    def test_same_seed_same_order(self):
        repo = FakePaperRepository(_rows())
        p1 = plan_batch(repo, "heat_environment", "/nas", seed="abc", limit=10)
        repo2 = FakePaperRepository(_rows())
        p2 = plan_batch(repo2, "heat_environment", "/nas", seed="abc", limit=10)
        assert [c.ut for c in p1.candidates] == [c.ut for c in p2.candidates]

    def test_different_seed_may_differ(self):
        repo = FakePaperRepository(_rows())
        p1 = plan_batch(repo, "heat_environment", "/nas", seed="abc", limit=10)
        p2 = plan_batch(repo, "heat_environment", "/nas", seed="xyz", limit=10)
        # order may or may not differ, but set is identical
        assert {c.ut for c in p1.candidates} == {c.ut for c in p2.candidates}


class TestSuggestChannel:
    def test_no_doi(self):
        assert suggest_channel(None, False) == "title-resolve"

    def test_oa_publisher(self):
        assert suggest_channel("10.3390/x", True) == "oa-direct"

    def test_elsevier(self):
        assert suggest_channel("10.1016/x", False) == "api:elsevier"

    def test_campus_ip(self):
        assert suggest_channel("10.1007/x", False) == "campus-ip"

    def test_blocked(self):
        assert suggest_channel("10.1080/x", False) == "blocked"
