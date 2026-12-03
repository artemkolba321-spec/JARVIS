"""QML-based Jarvis desktop UI, keeping the existing Python Brain."""
from pathlib import Path
import logging

from PySide6.QtCore import QObject, Property, Signal, Slot, QSignalBlocker, QUrl
from PySide6.QtGui import QIcon
from PySide6.QtQml import QQmlApplicationEngine
from PySide6.QtWidgets import QMenu, QStyle, QSystemTrayIcon

from brain import Brain

log = logging.getLogger("buddy.ui")
HERE = Path(__file__).resolve().parent
QML_FILE = HERE / "ui" / "qml" / "Main.qml"


class Bridge(QObject):
    """Thread-safe signals consumed by Brain and forwarded to QML."""
    mood = Signal(str)
    caption = Signal(str, float)
    speaking = Signal(bool)
    amplitude = Signal(float)


class JarvisBackend(QObject):
    moodChanged = Signal()
    captionChanged = Signal()
    speakingChanged = Signal()
    amplitudeChanged = Signal()
    mutedChanged = Signal()
    talkRequested = Signal()
    muteRequested = Signal(bool)

    def __init__(self, bridge, cfg):
        super().__init__()
        self._mood = "sleepy"
        self._caption = "Запускаю локальный интеллект…"
        self._speaking = False
        self._amplitude = 0.0
        self._muted = False
        self._model = str(cfg.get("llm", {}).get("model", "Ollama"))
        self._stt = str(cfg.get("stt", {}).get("model", "Whisper"))
        self._wake = str((cfg.get("wake", {}).get("words") or ["hey_jarvis"])[0])
        self._wake = Path(self._wake).stem.replace("_", " ").upper()

        bridge.mood.connect(self.setMood)
        bridge.caption.connect(self.setCaption)
        bridge.speaking.connect(self.setSpeaking)
        bridge.amplitude.connect(self.setAmplitude)

    @Property(str, notify=moodChanged)
    def mood(self):
        return self._mood

    @Property(str, notify=captionChanged)
    def caption(self):
        return self._caption

    @Property(bool, notify=speakingChanged)
    def speaking(self):
        return self._speaking

    @Property(float, notify=amplitudeChanged)
    def amplitude(self):
        return self._amplitude

    @Property(bool, notify=mutedChanged)
    def muted(self):
        return self._muted

    @Property(str, constant=True)
    def modelName(self):
        return self._model

    @Property(str, constant=True)
    def sttModel(self):
        return self._stt

    @Property(str, constant=True)
    def wakeName(self):
        return self._wake

    @Slot(str)
    def setMood(self, mood):
        if mood != self._mood:
            self._mood = mood
            self.moodChanged.emit()

    @Slot(str, float)
    def setCaption(self, caption, seconds=5.0):
        caption = " ".join(str(caption).split())
        if caption != self._caption:
            self._caption = caption
            self.captionChanged.emit()

    @Slot(bool)
    def setSpeaking(self, speaking):
        speaking = bool(speaking)
        if speaking != self._speaking:
            self._speaking = speaking
            self.speakingChanged.emit()

    @Slot(float)
    def setAmplitude(self, amplitude):
        amplitude = max(0.0, min(1.0, float(amplitude)))
        if abs(amplitude - self._amplitude) > 0.015:
            self._amplitude = amplitude
            self.amplitudeChanged.emit()

    @Slot(bool)
    def setMuted(self, muted):
        muted = bool(muted)
        if muted != self._muted:
            self._muted = muted
            self.mutedChanged.emit()
            self.muteRequested.emit(muted)

    @Slot()
    def toggleMuted(self):
        self.setMuted(not self._muted)

    @Slot()
    def talk(self):
        if self._muted:
            self.setCaption("Микрофон выключен. Включи его в панели управления.", 4.0)
            return
        self.talkRequested.emit()



def launch_qml(app, cfg, args):
    """Create the QML window, system tray and the existing Python Brain."""
    app.setApplicationName("Jarvis")
    app.setOrganizationName("Jarvis")
    app.setQuitOnLastWindowClosed(False)

    bridge = Bridge()
    backend = JarvisBackend(bridge, cfg)
    engine = QQmlApplicationEngine()
    engine.rootContext().setContextProperty("jarvis", backend)
    engine.load(QUrl.fromLocalFile(str(QML_FILE)))

    roots = engine.rootObjects()
    if not roots:
        log.error("Could not load QML interface: %s", QML_FILE)
        return 2
    if args.check_qml:
        log.info("QML interface loaded successfully: %s", QML_FILE)
        return 0
    window = roots[0]

    # The tray is independent of the QML window. Closing the window hides it.
    tray_icon = app.style().standardIcon(QStyle.SP_ComputerIcon)
    tray = QSystemTrayIcon(QIcon(tray_icon), app)
    tray.setToolTip("Jarvis — локальный интеллектуальный помощник")

    menu = QMenu()
    show_action = menu.addAction("Показать Jarvis")
    talk_action = menu.addAction("Сказать команду")
    mute_action = menu.addAction("Отключить микрофон")
    mute_action.setCheckable(True)
    menu.addSeparator()
    quit_action = menu.addAction("Полностью выйти")

    def show_window():
        window.show()
        window.raise_()
        window.requestActivate()

    show_action.triggered.connect(show_window)
    talk_action.triggered.connect(lambda: (show_window(), backend.talk()))
    mute_action.toggled.connect(backend.setMuted)
    quit_action.triggered.connect(app.quit)
    tray.setContextMenu(menu)
    tray.activated.connect(
        lambda reason: show_window()
        if reason == QSystemTrayIcon.DoubleClick else None
    )
    tray.show()

    def sync_mute_action(muted):
        blocker = QSignalBlocker(mute_action)
        mute_action.setChecked(bool(muted))
        mute_action.setText("Включить микрофон" if muted else "Отключить микрофон")
        del blocker

    backend.mutedChanged.connect(sync_mute_action)
    backend.talkRequested.connect(lambda: brain.talk_now.set() if "brain" in brain_ref else None)
    backend.muteRequested.connect(lambda muted: brain_ref["brain"].set_muted(muted) if "brain" in brain_ref else None)

    brain_ref = {}
    if not args.demo:
        brain = Brain(
            cfg,
            bridge,
            set_amp=bridge.amplitude.emit,
            base_dir=args.config.resolve().parent,
        )
        brain_ref["brain"] = brain
        brain.start()
    else:
        backend.setCaption("Демо интерфейса Jarvis. Голосовой движок не запущен.", 8.0)
        backend.setMood("neutral")

    # These local references remain alive while app.exec() runs.
    return app.exec()
