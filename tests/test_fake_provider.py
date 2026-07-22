"""Tests for the Fake provider: probe + fetch + failure simulation."""
from paper_download_mcp.adapters.fake import FakeProvider


class TestFakeProvider:
    def test_probe_positive(self):
        p = FakeProvider()
        assert p.probe("10.1016/x") is True

    def test_probe_fail_set(self):
        p = FakeProvider(fail_for={"10.1016/bad"})
        assert p.probe("10.1016/bad") is False
        assert p.probe("10.1016/good") is True

    def test_fetch_success(self):
        p = FakeProvider()
        out = p.fetch("10.1016/x")
        assert out.success is True
        assert out.temp_path.endswith(".pdf")
        assert out.source == "fake:demo"

    def test_fetch_failure(self):
        p = FakeProvider(fail_for={"10.1016/miss"})
        out = p.fetch("10.1016/miss")
        assert out.success is False
        assert out.fail_class is not None
