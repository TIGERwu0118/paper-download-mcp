"""Tests for pure policy functions."""
import os

from paper_download_mcp.policy import (
    UNKNOWN_PUBLISHER,
    UNKNOWN_YEAR,
    infer_publisher,
    normalize_ut,
    plan_output_path,
)


class TestInferPublisher:
    def test_elsevier(self):
        assert infer_publisher("10.1016/j.eng.2016.01.008") == "Elsevier"

    def test_mdpi(self):
        assert infer_publisher("10.3390/architecture6010032") == "MDPI"

    def test_springer(self):
        assert infer_publisher("10.1007/s13198-026-03244-6") == "Springer"

    def test_wiley_variants(self):
        assert infer_publisher("10.1002/2015WR017574") == "Wiley"
        assert infer_publisher("10.1029/2020WR028") == "Wiley-AGU"

    def test_taylor_francis(self):
        assert infer_publisher("10.1080/10420150.2019.1") == "Taylor-Francis"

    def test_no_doi(self):
        assert infer_publisher(None) == UNKNOWN_PUBLISHER
        assert infer_publisher("") == UNKNOWN_PUBLISHER

    def test_unknown_prefix(self):
        assert infer_publisher("10.9999/foo") == UNKNOWN_PUBLISHER


class TestNormalizeUt:
    def test_replaces_colon(self):
        assert normalize_ut("WOS:001398435900001") == "WOS_001398435900001"

    def test_already_normalized(self):
        assert normalize_ut("WOS_001398435900001") == "WOS_001398435900001"

    def test_empty(self):
        assert normalize_ut("") == ""


class TestPlanOutputPath:
    def test_basic(self):
        path = plan_output_path("/nas/root", 2025, "Elsevier", "WOS:000123456700001")
        assert path == os.path.join("/nas/root", "2025", "Elsevier", "WOS_000123456700001.pdf")

    def test_missing_year_bucket(self):
        path = plan_output_path("/nas/root", None, "MDPI", "WOS:1")
        assert os.sep + UNKNOWN_YEAR + os.sep in path

    def test_missing_publisher_bucket(self):
        path = plan_output_path("/nas/root", 2024, None, "WOS:1")
        assert os.sep + UNKNOWN_PUBLISHER + os.sep in path

    def test_no_creation(self, tmp_path):
        # path computed but nothing created on disk
        target = tmp_path / "store"
        path = plan_output_path(str(target), 2025, "Springer", "WOS:9")
        assert not target.exists()
        assert path.endswith("WOS_9.pdf")
