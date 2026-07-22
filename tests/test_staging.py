"""Tests for staging: record success/failure, verify, discard."""
import os

from paper_download_mcp.staging import Staging
from paper_download_mcp.models import FailClass


def test_record_success_and_verify(tmp_path):
    s = Staging(str(tmp_path))
    # write a fake downloaded file
    src = tmp_path / "raw.pdf"
    src.write_bytes(b"%PDF-1.4 test")
    art = s.record_success("10.1/x", "fake", "fake:demo", str(src))
    assert art.status.value == "success"
    assert os.path.exists(art.temp_path)
    assert art.byte_size > 0
    # discard
    assert s.discard(art.artifact_id) is True
    assert not os.path.exists(art.temp_path)


def test_record_failure(tmp_path):
    s = Staging(str(tmp_path))
    art = s.record_failure("10.1/x", "elsevier", FailClass.HTTP_404, "not found")
    assert art.status.value == "failed"
    assert art.fail_class == FailClass.HTTP_404
    assert art.temp_path == ""


def test_discard_missing(tmp_path):
    s = Staging(str(tmp_path))
    assert s.discard("nonexistent") is False
