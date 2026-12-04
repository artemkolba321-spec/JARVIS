#!/usr/bin/env python3
"""Resumable, integrity-checked downloader for the on-device GGUF model.

The caller must run download() on a worker thread, never the Qt UI thread.
No model data is bundled in the APK.
"""
from __future__ import annotations

import hashlib
import json
import os
import shutil
import tempfile
import urllib.error
import urllib.request
from pathlib import Path
from typing import Callable


class ModelDownloadError(RuntimeError):
    """Raised when the model cannot be downloaded or verified."""


ProgressCallback = Callable[[int, int], None]
CancelCallback = Callable[[], bool]


class ModelDownloader:
    def __init__(self, manifest_path: str | Path):
        self.manifest_path = Path(manifest_path)
        try:
            self.manifest = json.loads(self.manifest_path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            raise ModelDownloadError(f"Cannot read model manifest: {exc}") from exc
        self._validate_manifest()

    def _validate_manifest(self) -> None:
        required = ("model_id", "revision", "filename", "download_url", "file_size_bytes", "sha256")
        if any(not self.manifest.get(key) for key in required):
            raise ModelDownloadError("Model manifest is missing required fields")
        expected = (
            f"https://huggingface.co/{self.manifest['model_id']}/resolve/"
            f"{self.manifest['revision']}/{self.manifest['filename']}"
        )
        if self.manifest["download_url"] != expected:
            raise ModelDownloadError("Model URL is not pinned to the declared Hugging Face revision")
        if Path(self.manifest["filename"]).name != self.manifest["filename"] or self.manifest["filename"] in {".", ".."}:
            raise ModelDownloadError("Model filename must be a plain file name")
        if len(self.manifest["revision"]) != 40:
            raise ModelDownloadError("Model revision must be a full commit SHA")
        if len(self.manifest["sha256"]) != 64:
            raise ModelDownloadError("Model SHA-256 must contain 64 hexadecimal characters")
        try:
            int(self.manifest["sha256"], 16)
        except ValueError as exc:
            raise ModelDownloadError("Model SHA-256 is not hexadecimal") from exc
        if not isinstance(self.manifest["file_size_bytes"], int) or self.manifest["file_size_bytes"] <= 0:
            raise ModelDownloadError("Model size must be a positive integer")

    @property
    def filename(self) -> str:
        return self.manifest["filename"]

    def is_installed(self, model_dir: str | Path) -> bool:
        target = Path(model_dir) / self.filename
        return target.is_file() and self._verify(target)

    def download(
        self,
        model_dir: str | Path,
        progress: ProgressCallback | None = None,
        cancelled: CancelCallback | None = None,
    ) -> Path:
        """Download to a .part file, resume where possible, verify, then atomically install."""
        directory = Path(model_dir)
        directory.mkdir(parents=True, exist_ok=True)
        target = directory / self.filename
        partial = directory / (self.filename + ".part")
        expected_size = self.manifest["file_size_bytes"]
        expected_hash = self.manifest["sha256"]

        if target.is_file():
            if self._verify(target):
                if progress:
                    progress(expected_size, expected_size)
                return target
            target.unlink()

        if shutil.disk_usage(directory).free < max(64 * 1024 * 1024, expected_size - partial.stat().st_size if partial.exists() else expected_size):
            raise ModelDownloadError("Not enough free storage to download the model")

        offset = partial.stat().st_size if partial.exists() else 0
        if offset > expected_size:
            partial.unlink()
            offset = 0

        request = urllib.request.Request(self.manifest["download_url"], headers={
            "User-Agent": "JARVIS-Android/1.0",
            **({"Range": f"bytes={offset}-"} if offset else {}),
        })
        try:
            response = urllib.request.urlopen(request, timeout=45)
        except (OSError, urllib.error.URLError) as exc:
            raise ModelDownloadError(f"Model download failed: {exc}") from exc

        with response:
            status = getattr(response, "status", response.getcode())
            if offset and status == 206:
                mode = "ab"
                downloaded = offset
            elif status == 200:
                mode = "wb"
                downloaded = 0
            else:
                raise ModelDownloadError(f"Unexpected download response: HTTP {status}")

            if downloaded == 0:
                partial.unlink(missing_ok=True)
            try:
                with partial.open(mode) as stream:
                    while True:
                        if cancelled and cancelled():
                            raise ModelDownloadError("Model download cancelled; partial data was kept for resume")
                        chunk = response.read(1024 * 1024)
                        if not chunk:
                            break
                        stream.write(chunk)
                        downloaded += len(chunk)
                        if downloaded > expected_size:
                            raise ModelDownloadError("Downloaded model is larger than the manifest size")
                        if progress:
                            progress(downloaded, expected_size)
                    stream.flush()
                    os.fsync(stream.fileno())
            except ModelDownloadError:
                raise
            except OSError as exc:
                raise ModelDownloadError(f"Could not save model data: {exc}") from exc

        if partial.stat().st_size != expected_size:
            raise ModelDownloadError(
                f"Incomplete model: received {partial.stat().st_size} of {expected_size} bytes; retry to resume"
            )
        if not self._verify(partial):
            partial.unlink(missing_ok=True)
            raise ModelDownloadError("Model SHA-256 verification failed; corrupt data was discarded")

        partial.replace(target)
        return target

    def _verify(self, path: Path) -> bool:
        if path.stat().st_size != self.manifest["file_size_bytes"]:
            return False
        digest = hashlib.sha256()
        with path.open("rb") as stream:
            for chunk in iter(lambda: stream.read(1024 * 1024), b""):
                digest.update(chunk)
        return digest.hexdigest() == self.manifest["sha256"]
