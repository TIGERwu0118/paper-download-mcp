"""Tests for Elsevier provider: probe + unavailable guard."""
from paper_download_mcp.adapters.elsevier import ElsevierProvider
from paper_download_mcp.models import FailClass


class TestElsevierProvider:
    def test_probe_elsevier_doi(self):
        p = ElsevierProvider(api_key=None, enabled=False)
        assert p.probe("10.1016/j.x.2024.001") is True

    def test_probe_non_elsevier(self):
        p = ElsevierProvider(api_key=None, enabled=False)
        assert p.probe("10.3390/x") is False

    def test_unavailable_when_disabled(self):
        p = ElsevierProvider(api_key=None, enabled=False)
        assert p.available() is False
        out = p.fetch("10.1016/x")
        assert out.success is False
        assert out.fail_class == FailClass.PROVIDER_UNAVAILABLE
