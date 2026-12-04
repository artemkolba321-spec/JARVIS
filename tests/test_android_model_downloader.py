#!/usr/bin/env python3
"""Offline tests for resumable model download and integrity verification."""
import hashlib
import http.server
import json
import tempfile
import threading
import unittest
from pathlib import Path

from android_app.model_downloader import ModelDownloader, ModelDownloadError


PAYLOAD = (b"jarvis-model-fixture-" * 4096) + b"end"
DIGEST = hashlib.sha256(PAYLOAD).hexdigest()


class Handler(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        start = 0
        if self.headers.get("Range"):
            start = int(self.headers["Range"].split("=")[1].split("-")[0])
        body = PAYLOAD[start:]
        self.send_response(206 if start else 200)
        if start:
            self.send_header("Content-Range", f"bytes {start}-{len(PAYLOAD)-1}/{len(PAYLOAD)}")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *_args):
        pass


class DownloaderTests(unittest.TestCase):
    def setUp(self):
        self.server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.manifest = self.root / "model.json"
        port = self.server.server_address[1]
        data = {
            "model_id": "test/model", "revision": "a" * 40, "filename": "fixture.gguf",
            "download_url": f"https://huggingface.co/test/model/resolve/{'a' * 40}/fixture.gguf",
            "file_size_bytes": len(PAYLOAD), "sha256": DIGEST,
        }
        self.manifest.write_text(json.dumps(data), encoding="utf-8")
        self.downloader = ModelDownloader(self.manifest)
        self.downloader.manifest["download_url"] = f"http://127.0.0.1:{port}/fixture.gguf"

    def tearDown(self):
        self.server.shutdown()
        self.server.server_close()
        self.temp.cleanup()

    def test_download_verifies_and_installs_atomically(self):
        target = self.downloader.download(self.root / "models")
        self.assertEqual(target.read_bytes(), PAYLOAD)
        self.assertFalse(target.with_name(target.name + ".part").exists())
        self.assertTrue(self.downloader.is_installed(self.root / "models"))

    def test_interrupted_download_resumes_from_partial_file(self):
        calls = {"count": 0}
        def cancel_after_first_chunk():
            calls["count"] += 1
            return calls["count"] > 1

        model_dir = self.root / "resumed"
        with self.assertRaises(ModelDownloadError):
            self.downloader.download(model_dir, cancelled=cancel_after_first_chunk)
        partial = model_dir / "fixture.gguf.part"
        self.assertGreater(partial.stat().st_size, 0)
        self.assertLess(partial.stat().st_size, len(PAYLOAD))

        target = self.downloader.download(model_dir)
        self.assertEqual(target.read_bytes(), PAYLOAD)
        self.assertFalse(partial.exists())

    def test_bad_hash_is_rejected(self):
        self.downloader.manifest["sha256"] = "0" * 64
        with self.assertRaises(ModelDownloadError):
            self.downloader.download(self.root / "bad")


if __name__ == "__main__":
    unittest.main()
