"""Integration-ish tests for server tools using the Fake provider only."""
import json

from paper_download_mcp.server import (
    paper_download_fetch,
    paper_download_discard_artifact,
    paper_download_health,
    paper_download_list_providers,
    paper_download_probe,
    paper_download_verify_artifact,
)


def test_health():
    out = json.loads(paper_download_health())
    assert out["status"] == "ok"
    assert "staging_dir" in out
    assert any(p["name"] == "fake" for p in out["providers"])


def test_list_providers():
    out = json.loads(paper_download_list_providers())
    names = [p["name"] for p in out["providers"]]
    assert "fake" in names


def test_probe_and_fetch_flow():
    probe = json.loads(paper_download_probe("10.1016/x"))
    assert probe["fetchable"] is True
    fetched = json.loads(paper_download_fetch("10.1016/x"))
    aid = fetched["artifact_id"]
    assert fetched["status"] == "success"
    ver = json.loads(paper_download_verify_artifact(aid))
    assert ver["exists"] is True
    assert ver["is_pdf"] is True
    disc = json.loads(paper_download_discard_artifact(aid))
    assert disc["discarded"] is True


def test_fetch_no_provider_match():
    # identifier nothing probes positive for beyond fake; fake probes all true,
    # so force a miss via an explicit unavailable hint
    fetched = json.loads(paper_download_fetch("10.1016/x", provider_hint="nonexistent"))
    assert fetched["status"] == "failed"
