"""Integration-ish tests for server tools.

Uses provider_hint='fake' to force the fake provider, so no browser/network
is needed and real publisher providers (which need cloakbrowser) are bypassed.
"""
import json

from paper_download_mcp.server import (
    paper_download_fetch,
    paper_download_discard_artifact,
    paper_download_health,
    paper_download_list_providers,
    paper_download_probe,
    paper_download_verify_artifact,
)

_FAKE = "fake"  # hint to force the fake provider without browser


def test_health():
    out = json.loads(paper_download_health())
    assert out["status"] == "ok"
    assert "staging_dir" in out
    assert any(p["name"] == "fake" for p in out["providers"])


def test_list_providers():
    out = json.loads(paper_download_list_providers())
    names = [p["name"] for p in out["providers"]]
    assert "fake" in names
    assert "mdpi" in names
    assert "springer" in names


def test_probe_and_fetch_flow():
    probe = json.loads(paper_download_probe("10.9999/x", provider_hint=_FAKE))
    assert probe["fetchable"] is True
    fetched = json.loads(paper_download_fetch("10.9999/x", provider_hint=_FAKE))
    aid = fetched["artifact_id"]
    assert fetched["status"] == "success"
    ver = json.loads(paper_download_verify_artifact(aid))
    assert ver["exists"] is True
    assert ver["is_pdf"] is True
    disc = json.loads(paper_download_discard_artifact(aid))
    assert disc["discarded"] is True


def test_fetch_no_provider_match():
    fetched = json.loads(paper_download_fetch("10.9999/x", provider_hint="nonexistent"))
    assert fetched["status"] == "failed"


def test_doi_prefix_routing():
    """Real providers are matched by DOI prefix; fake is last resort."""
    from paper_download_mcp.server import _build_providers, _config, _find_provider
    ps = _build_providers(_config())
    assert _find_provider(ps, "10.3390/x", None).name == "mdpi"
    assert _find_provider(ps, "10.1007/s1", None).name == "springer"
    assert _find_provider(ps, "10.9999/zzz", None).name == "fake"
