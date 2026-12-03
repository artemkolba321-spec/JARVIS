#!/usr/bin/env python3
"""Render the existing JARVIS QML reactor mark to transparent PNG files.

Examples:
  python scripts/export_qml_logo.py --all
  python scripts/export_qml_logo.py --source desktop --output dist/jarvis.png
  python scripts/export_qml_logo.py --source android --size 2048
"""
from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path

# Must be set before importing PySide6.
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ.setdefault("QT_QUICK_BACKEND", "software")
os.environ.setdefault("QSG_RHI_BACKEND", "software")

from PySide6.QtCore import QObject, Property, QSize, QTimer, QUrl, Slot
from PySide6.QtGui import QGuiApplication
from PySide6.QtQml import QQmlApplicationEngine
from PySide6.QtQuick import QQuickItem


ROOT = Path(__file__).resolve().parents[1]
QML_SOURCES = {
    "desktop": ROOT / "ui/qml/Desktop.qml",
    "mobile": ROOT / "ui/qml/Mobile.qml",
    "android": ROOT / "android_app/ui/qml/Android.qml",
}


class DesktopDummy(QObject):
    """Offline view-model stub so the complete desktop/mobile QML can load."""

    @Property(bool, constant=True)
    def muted(self): return False

    @Property(str, constant=True)
    def mood(self): return "neutral"

    @Property(bool, constant=True)
    def speaking(self): return False

    @Property(float, constant=True)
    def amplitude(self): return 0.0

    @Property(str, constant=True)
    def caption(self): return ""

    @Property(str, constant=True)
    def modelName(self): return "qwen3:8b"

    @Property("QVariantList", constant=True)
    def inputDevices(self): return ["Default"]

    @Property(str, constant=True)
    def inputDevice(self): return "default"

    @Property("QVariantList", constant=True)
    def availableModels(self): return ["qwen3:8b"]

    @Property(str, constant=True)
    def settingsMessage(self): return ""

    @Property(bool, constant=True)
    def importRunning(self): return False

    @Property(str, constant=True)
    def wakeName(self): return "HEY JARVIS"

    @Slot()
    def refreshInputDevices(self): pass

    @Slot()
    def refreshModels(self): pass

    @Slot()
    def talk(self): pass

    @Slot()
    def toggleMuted(self): pass

    @Slot(bool)
    def setMuted(self, _muted): pass

    @Slot(str)
    def saveInputDevice(self, _device): pass

    @Slot(str)
    def saveModel(self, _model): pass

    @Slot(result=str)
    def chooseGGUFFile(self): return ""

    @Slot(str, str)
    def importGGUF(self, _path, _tag): pass


class AndroidDummy(QObject):
    """Offline view-model stub for the Android QML screen."""

    @Property(str, constant=True)
    def apiToken(self): return ""

    @Property(bool, constant=True)
    def busy(self): return False

    @Property(bool, constant=True)
    def connected(self): return False

    @Property("QVariantList", constant=True)
    def messages(self): return []

    @Property(str, constant=True)
    def modelName(self): return "JARVIS"

    @Property(str, constant=True)
    def serverUrl(self): return ""

    @Property(str, constant=True)
    def statusText(self): return "OFFLINE RENDER"

    @Slot()
    def clearChat(self): pass

    @Slot(str, result=bool)
    def sendMessage(self, _message): return False

    @Slot(str, str)
    def saveConnection(self, _server, _token): pass


def render_one(app: QGuiApplication, source: Path, output: Path, size: int, android: bool) -> None:
    engine = QQmlApplicationEngine()
    backend = AndroidDummy() if android else DesktopDummy()
    engine.rootContext().setContextProperty("jarvis", backend)
    engine.load(QUrl.fromLocalFile(str(source)))

    roots = engine.rootObjects()
    if not roots:
        errors = "\n".join(error.toString() for error in engine.errors())
        raise RuntimeError(f"Qt could not load {source}:\n{errors}")

    window = roots[0]
    window.show()
    app.processEvents()

    logo = window.findChild(QQuickItem, "jarvisReactorLogo")
    if logo is None:
        raise RuntimeError(
            f"QML item 'jarvisReactorLogo' not found in {source}. "
            "The logo objectName marker is missing."
        )

    # Let layouts settle before grabbing the item subtree. The item itself has
    # no background, so the resulting PNG keeps transparent pixels around it.
    app.processEvents()
    result_state = {"image": None, "error": None}

    def on_ready(grab_result):
        image = grab_result.image()
        if image.isNull():
            result_state["error"] = "Qt returned an empty image."
        else:
            output.parent.mkdir(parents=True, exist_ok=True)
            if not image.save(str(output), "PNG"):
                result_state["error"] = f"Could not write PNG: {output}"
            else:
                result_state["image"] = image
        app.quit()

    grab = logo.grabToImage(QSize(size, size))
    if grab is None:
        raise RuntimeError(f"Qt could not capture the logo from {source}")
    grab.ready.connect(lambda: on_ready(grab))
    QTimer.singleShot(15000, app.quit)
    app.exec()

    if result_state["error"]:
        raise RuntimeError(result_state["error"])
    if result_state["image"] is None:
        raise RuntimeError(f"Timed out while rendering {source}")

    print(f"PNG created: {output} ({size}x{size}, transparent)")
    engine.deleteLater()
    app.processEvents()


def main() -> int:
    parser = argparse.ArgumentParser(description="Export JARVIS QML reactor logo as transparent PNG.")
    parser.add_argument(
        "--source",
        choices=("desktop", "mobile", "android", "all"),
        default="all",
        help="Which QML logo to render (default: all).",
    )
    parser.add_argument("--output", type=Path, help="Output PNG path; only valid with one source.")
    parser.add_argument("--output-dir", type=Path, default=ROOT / "dist/branding")
    parser.add_argument("--size", type=int, default=1024, help="Square PNG size in pixels (default: 1024).")
    args = parser.parse_args()

    if args.size < 64 or args.size > 8192:
        parser.error("--size must be between 64 and 8192 pixels")

    sources = list(QML_SOURCES) if args.source == "all" else [args.source]
    if args.output and len(sources) != 1:
        parser.error("--output can only be used with a single --source")

    app = QGuiApplication([sys.argv[0]])
    failures = 0
    for name in sources:
        source = QML_SOURCES[name]
        output = args.output.expanduser().resolve() if args.output else (
            args.output_dir.expanduser().resolve() / f"jarvis-logo-{name}.png"
        )
        if not source.is_file():
            print(f"Missing QML source: {source}", file=sys.stderr)
            failures += 1
            continue
        try:
            render_one(app, source, output, args.size, android=(name == "android"))
        except Exception as exc:  # noqa: BLE001
            print(f"[{name}] ERROR: {exc}", file=sys.stderr)
            failures += 1

    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
