"""Tests for config validation."""
from paper_download_mcp.config import is_absolute_output_dir


class TestOutputDirValidation:
    def test_absolute_ok(self):
        assert is_absolute_output_dir("/mnt/nas/store") is True
        assert is_absolute_output_dir("/home/wst/papers") is True

    def test_empty_rejected(self):
        assert is_absolute_output_dir("") is False
        assert is_absolute_output_dir("   ") is False

    def test_relative_rejected(self):
        assert is_absolute_output_dir("papers/store") is False
        assert is_absolute_output_dir("./store") is False

    def test_traversal_rejected(self):
        assert is_absolute_output_dir("/nas/../etc") is False
        assert is_absolute_output_dir("/nas/year/../other") is False
