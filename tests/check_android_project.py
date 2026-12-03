#!/usr/bin/env python3
"""Static contract checks between Android QML, backend and entry point."""
import re
from pathlib import Path

root = Path(__file__).resolve().parents[1] / "android_app"
qml = (root / "ui/qml/Android.qml").read_text(encoding="utf-8")
backend = (root / "android_backend.py").read_text(encoding="utf-8")
main = (root / "main.py").read_text(encoding="utf-8")

refs = sorted(set(re.findall(r"jarvis\.([A-Za-z_]\w*)", qml)))
missing = [name for name in refs if not (
    re.search(rf"def\s+{re.escape(name)}\s*\(", backend)
    or re.search(rf"def\s+{re.escape(name)}\s*\n", backend)
)]
if missing:
    raise SystemExit("QML references not found in Android backend: " + ", ".join(missing))

for required in ("connected", "busy", "statusText", "modelName", "serverUrl", "apiToken", "messages"):
    if not re.search(rf"def\s+{required}\s*\(", backend):
        raise SystemExit(f"Missing Android backend property: {required}")

if "from brain import" in main or "import brain" in main:
    raise SystemExit("Android entry point must not import the desktop Brain/audio stack")
if not (root / "ui/qml/Android.qml").is_file():
    raise SystemExit("Android QML missing")
if "QGuiApplication" not in main or "QQmlApplicationEngine" not in main:
    raise SystemExit("Android entry point is not a Qt Quick application")

print("PASS: all QML-to-backend references exist")
print("PASS: Android entry point is independent from desktop Brain/audio stack")
print("PASS: Android QML and Qt Quick entry point exist")
