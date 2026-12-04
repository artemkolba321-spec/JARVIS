#!/usr/bin/env python3
"""Validate the pinned Android model source manifest without downloading 5 GB."""
import json
from pathlib import Path
from urllib.parse import urlparse

root = Path(__file__).resolve().parents[1]
manifest_path = root / "android_app" / "model.json"
data = json.loads(manifest_path.read_text(encoding="utf-8"))

expected = {
    "model_id": "Qwen/Qwen3-8B-GGUF",
    "filename": "Qwen3-8B-Q4_K_M.gguf",
    "format": "GGUF",
    "quantization": "Q4_K_M",
    "license": "Apache-2.0",
    "runtime": "llama.cpp",
}
for key, value in expected.items():
    if data.get(key) != value:
        raise SystemExit(f"Unexpected model manifest value for {key}: {data.get(key)!r}")

for key in ("source", "download_url"):
    parsed = urlparse(data.get(key, ""))
    if parsed.scheme != "https" or parsed.netloc != "huggingface.co":
        raise SystemExit(f"{key} must be an HTTPS Hugging Face URL")

if not isinstance(data.get("revision"), str) or len(data["revision"]) != 40:
    raise SystemExit("Hugging Face revision must be pinned to a full 40-character commit")
if data.get("file_size_bytes") != 5027783488:
    raise SystemExit("Unexpected model file size; refresh the manifest from Hugging Face metadata")
if data.get("sha256") != "d98cdcbd03e17ce47681435b5150e34c1417f50b5c0019dd560e4882c5745785":
    raise SystemExit("Unexpected model SHA-256; refresh the manifest from Hugging Face metadata")
expected_url = "https://huggingface.co/" + data["model_id"] + "/resolve/" + data["revision"] + "/" + data["filename"]
if data.get("download_url") != expected_url:
    raise SystemExit("Model download URL must use the pinned revision and exact filename")

print("PASS: Qwen3-8B GGUF model source and quantization are configured")
print("NOTE: resumable SHA-256-verified downloader exists; app startup and local inference integration remain in progress")
