"""Short-lived artifact staging area.

Artifacts live in a temp directory and are addressed by artifact_id. The staging
area is NOT a project asset store: callers must move verified artifacts to final
storage and then discard the staged copy.
"""
from __future__ import annotations

import hashlib
import os
import shutil
import time
import uuid

from .models import Artifact, FailClass, FetchStatus


class Staging:
    def __init__(self, staging_dir: str) -> None:
        self.dir = staging_dir
        os.makedirs(self.dir, exist_ok=True)
        self._artifacts: dict[str, Artifact] = {}

    def _path_for(self, artifact_id: str) -> str:
        return os.path.join(self.dir, f"{artifact_id}.pdf")

    @staticmethod
    def sha256_file(path: str) -> str:
        h = hashlib.sha256()
        with open(path, "rb") as f:
            for chunk in iter(lambda: f.read(1 << 16), b""):
                h.update(chunk)
        return h.hexdigest()

    @staticmethod
    def page_count(path: str) -> int | None:
        """Return PDF page count via pdfinfo, or None if unavailable/invalid."""
        import subprocess

        try:
            out = subprocess.run(
                ["pdfinfo", path], capture_output=True, text=True, timeout=15
            ).stdout
            for line in out.splitlines():
                if line.startswith("Pages:"):
                    return int(line.split(":", 1)[1].strip())
        except Exception:
            return None
        return None

    def record_success(
        self, identifier: str, provider: str, source: str, temp_path: str
    ) -> Artifact:
        artifact_id = uuid.uuid4().hex[:16]
        dest = self._path_for(artifact_id)
        # move the downloaded bytes into staging under the artifact id
        shutil.move(temp_path, dest)
        size = os.path.getsize(dest)
        sha = self.sha256_file(dest)
        pages = self.page_count(dest)
        art = Artifact(
            artifact_id=artifact_id,
            identifier=identifier,
            provider=provider,
            temp_path=dest,
            source=source,
            byte_size=size,
            sha256=sha,
            page_count=pages,
            status=FetchStatus.SUCCESS,
            created_at=time.strftime("%Y-%m-%dT%H:%M:%S+08:00"),
        )
        self._artifacts[artifact_id] = art
        return art

    def record_failure(
        self, identifier: str, provider: str, fail_class: FailClass, detail: str
    ) -> Artifact:
        artifact_id = uuid.uuid4().hex[:16]
        art = Artifact(
            artifact_id=artifact_id,
            identifier=identifier,
            provider=provider,
            temp_path="",
            source="",
            byte_size=0,
            status=FetchStatus.FAILED,
            fail_class=fail_class,
            detail=detail,
            created_at=time.strftime("%Y-%m-%dT%H:%M:%S+08:00"),
        )
        self._artifacts[artifact_id] = art
        return art

    def get(self, artifact_id: str) -> Artifact | None:
        return self._artifacts.get(artifact_id)

    def discard(self, artifact_id: str) -> bool:
        art = self._artifacts.pop(artifact_id, None)
        if art is None:
            return False
        if art.temp_path and os.path.exists(art.temp_path):
            os.remove(art.temp_path)
        return True
