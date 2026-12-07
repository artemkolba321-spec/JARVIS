"""YAML-defined voice commands and background jobs for Jarvis."""
from __future__ import annotations

import logging
import random
import subprocess
import threading
from pathlib import Path

import yaml

log = logging.getLogger("buddy.commands")
_ALLOWED_TYPES = {"voice", "terminate", "shutdown", "job", "show"}


class CommandManager:
    """Loads user-authored commands from <project>/commands/*.yaml."""

    def __init__(self, directory: Path):
        self.directory = Path(directory) / "commands"
        self._lock = threading.RLock()
        self._jobs: dict[str, subprocess.Popen] = {}
        self.commands = []
        self.reload()

    @staticmethod
    def _normalize(value: str) -> str:
        return " ".join(str(value).casefold().split()).strip(" .,!?;:")

    def reload(self):
        loaded = []
        if not self.directory.exists():
            self.directory.mkdir(parents=True, exist_ok=True)
        for path in sorted((*self.directory.glob("*.yaml"), *self.directory.glob("*.yml"))):
            try:
                data = yaml.safe_load(path.read_text(encoding="utf-8"))
                if not isinstance(data, dict):
                    raise ValueError("корень YAML должен быть объектом")
                name = str(data.get("name", "")).strip()
                kind = str(data.get("type", "")).strip().lower()
                triggers = data.get("triggers")
                if not name or kind not in _ALLOWED_TYPES:
                    raise ValueError("нужны непустое name и type из voice/terminate/shutdown/job")
                if not isinstance(triggers, list) or not triggers:
                    raise ValueError("triggers должен быть непустым массивом")
                if any(not isinstance(item, str) or not item.strip() for item in triggers):
                    raise ValueError("каждый trigger должен быть непустой строкой")
                data["name"] = name
                data["type"] = kind
                data["triggers"] = [self._normalize(item) for item in triggers]
                if kind == "voice":
                    if not isinstance(data.get("response"), list) or not data["response"]:
                        raise ValueError("для voice поле response должно быть непустым массивом")
                    if any(not isinstance(item, str) or not item.strip() for item in data["response"]):
                        raise ValueError("каждый response должен быть непустой строкой")
                elif kind == "job":
                    command = data.get("command")
                    if not isinstance(command, list) or not command or any(
                        not isinstance(part, (str, int, float)) for part in command
                    ):
                        raise ValueError("для job поле command должно быть массивом аргументов процесса")
                    data["command"] = [str(part) for part in command]
                elif kind == "show":
                    steps = data.get("steps")
                    allowed_steps = {"weather", "news", "closing"}
                    if not isinstance(steps, list) or not steps or any(
                        step not in allowed_steps for step in steps
                    ):
                        raise ValueError("для show поле steps должно содержать weather/news/closing")
                    data["steps"] = steps
                loaded.append(data)
            except Exception as exc:
                log.error("Не удалось загрузить команду %s: %s", path, exc)
        self.commands = loaded
        log.info("Загружено YAML-команд: %d", len(loaded))

    def _match(self, text: str):
        phrase = self._normalize(text)
        if not phrase:
            return None
        for command in self.commands:
            for trigger in command["triggers"]:
                if trigger and trigger in phrase:
                    return command
        return None

    def _start_job(self, command):
        name = command["name"]
        with self._lock:
            previous = self._jobs.get(name)
            if previous and previous.poll() is None:
                return f"Фоновая задача «{name}» уже работает."
            process = subprocess.Popen(
                command["command"],
                cwd=str(self.directory.parent),
                stdin=subprocess.DEVNULL,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                shell=False,
                start_new_session=True,
            )
            self._jobs[name] = process
        return f"Запустил фоновую задачу «{name}» (PID {process.pid})."

    def terminate_jobs(self):
        stopped = []
        with self._lock:
            jobs = list(self._jobs.items())
            self._jobs.clear()
        for name, process in jobs:
            if process.poll() is None:
                try:
                    process.terminate()
                    stopped.append(name)
                except OSError:
                    log.exception("Не удалось остановить задачу %s", name)
        return stopped

    def dispatch(self, text: str):
        """Return None if unmatched, otherwise {response, shutdown}."""
        command = self._match(text)
        if command is None:
            return None

        kind = command["type"]
        response = ""
        should_shutdown = False
        try:
            if kind == "voice":
                response = random.choice(command["response"])
            elif kind == "job":
                response = self._start_job(command)
            elif kind == "terminate":
                stopped = self.terminate_jobs()
                response = (
                    "Остановил фоновые задачи: " + ", ".join(stopped) + "."
                    if stopped else "Сейчас нет работающих фоновых задач."
                )
            elif kind == "shutdown":
                self.terminate_jobs()
                response = str(command.get("response") or "Завершаю работу JARVIS.")
                should_shutdown = True
            elif kind == "show":
                return {"response": "", "shutdown": False, "show": command}
        except Exception as exc:
            log.exception("Ошибка команды %s", command["name"])
            response = f"Не удалось выполнить команду «{command['name']}»: {exc}"
        return {"response": response, "shutdown": should_shutdown}
