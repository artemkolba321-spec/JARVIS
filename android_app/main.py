#!/usr/bin/env python3
"""Jarvis Mobile companion client for Android (PySide6 + QML)."""
import logging
import sys
from pathlib import Path

from PySide6.QtCore import QUrl
from PySide6.QtGui import QGuiApplication
from PySide6.QtQml import QQmlApplicationEngine
from PySide6 import QtNetwork  # Include Qt Network support in Android deployment.

from android_backend import AndroidBackend


def main() -> int:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    app = QGuiApplication(sys.argv)
    app.setApplicationName("Jarvis")
    app.setOrganizationName("Jarvis")
    engine = QQmlApplicationEngine()
    backend = AndroidBackend()
    engine.rootContext().setContextProperty("jarvis", backend)
    qml_path = Path(__file__).resolve().parent / "ui" / "qml" / "Android.qml"
    if not qml_path.is_file():
        logging.error("Android QML was not found: %s", qml_path)
        return 2
    engine.load(QUrl.fromLocalFile(str(qml_path)))
    if not engine.rootObjects():
        logging.error("Failed to load Android QML: %s", qml_path)
        return 3
    backend.connectServer()
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
