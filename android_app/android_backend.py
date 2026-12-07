"""Android companion backend: connects to a Jarvis Core API over LAN/VPN."""
from __future__ import annotations

import json
import urllib.error
import urllib.request
from typing import Any

from PySide6.QtCore import QObject, Property, Signal, Slot, QThread, QSettings


class ApiWorker(QThread):
    finishedRequest = Signal(str, bool, str, object)

    def __init__(self, kind: str, url: str, token: str, payload: dict[str, Any] | None = None):
        super().__init__()
        self.kind = kind
        self.url = url.rstrip("/")
        self.token = token
        self.payload = payload or {}

    def run(self):
        try:
            endpoints = {
                "health": "/v1/health",
                "chat": "/v1/chat",
                "todo_list": "/v1/todo",
                "todo_action": "/v1/todo",
            }
            endpoint = self.url + endpoints[self.kind]
            headers = {"Authorization": f"Bearer {self.token}", "Accept": "application/json"}
            data = None
            method = "GET"
            if self.kind in ("chat", "todo_action"):
                method = "POST"
                data = json.dumps(self.payload, ensure_ascii=False).encode("utf-8")
                headers["Content-Type"] = "application/json; charset=utf-8"
            request = urllib.request.Request(endpoint, data=data, headers=headers, method=method)
            with urllib.request.urlopen(request, timeout=60 if self.kind == "chat" else 8) as response:
                raw = response.read(256 * 1024)
                result = json.loads(raw.decode("utf-8"))
            if not isinstance(result, dict) or not result.get("ok"):
                raise RuntimeError(str(result.get("error", "Некорректный ответ Jarvis Core")))
            self.finishedRequest.emit(self.kind, True, "", result)
        except urllib.error.HTTPError as exc:
            try:
                body = exc.read(16 * 1024).decode("utf-8", errors="replace")
                detail = json.loads(body).get("error", body)
            except Exception:
                detail = str(exc)
            self.finishedRequest.emit(self.kind, False, f"HTTP {exc.code}: {detail}", {})
        except Exception as exc:
            self.finishedRequest.emit(self.kind, False, f"{type(exc).__name__}: {exc}", {})


class AndroidBackend(QObject):
    connectedChanged = Signal()
    busyChanged = Signal()
    statusTextChanged = Signal()
    modelNameChanged = Signal()
    serverUrlChanged = Signal()
    apiTokenChanged = Signal()
    messagesChanged = Signal()
    todoTasksChanged = Signal()
    todoOpenRequested = Signal()

    def __init__(self):
        super().__init__()
        self._settings = QSettings("Jarvis", "JarvisMobile")
        self._server_url = str(self._settings.value("server_url", "http://192.168.1.10:8765"))
        self._api_token = str(self._settings.value("api_token", ""))
        self._connected = False
        self._busy = False
        self._status_text = "Укажи адрес Jarvis на компьютере в настройках"
        self._model_name = "Не подключено"
        self._messages: list[dict[str, str]] = []
        self._todo_tasks: list[dict[str, Any]] = []
        self._workers: list[ApiWorker] = []

    @Property(bool, notify=connectedChanged)
    def connected(self):
        return self._connected

    @Property(bool, notify=busyChanged)
    def busy(self):
        return self._busy

    @Property(str, notify=statusTextChanged)
    def statusText(self):
        return self._status_text

    @Property(str, notify=modelNameChanged)
    def modelName(self):
        return self._model_name

    @Property(str, notify=serverUrlChanged)
    def serverUrl(self):
        return self._server_url

    @Property(str, notify=apiTokenChanged)
    def apiToken(self):
        return self._api_token

    @Property("QVariantList", notify=messagesChanged)
    def messages(self):
        return self._messages

    @Property("QVariantList", notify=todoTasksChanged)
    def todoTasks(self):
        return self._todo_tasks

    def _set_status(self, text: str):
        if text != self._status_text:
            self._status_text = str(text)
            self.statusTextChanged.emit()

    def _set_connected(self, value: bool):
        value = bool(value)
        if value != self._connected:
            self._connected = value
            self.connectedChanged.emit()

    def _set_busy(self, value: bool):
        value = bool(value)
        if value != self._busy:
            self._busy = value
            self.busyChanged.emit()

    def _start_worker(self, worker: ApiWorker):
        self._workers.append(worker)
        worker.finishedRequest.connect(self._on_result)
        worker.finished.connect(lambda w=worker: self._drop_worker(w))
        worker.start()

    def _drop_worker(self, worker):
        try:
            self._workers.remove(worker)
        except ValueError:
            pass
        worker.deleteLater()

    @Slot(str, str, result=bool)
    def saveConnection(self, server_url: str, api_token: str):
        server_url = str(server_url).strip().rstrip("/")
        api_token = str(api_token).strip()
        if not server_url.startswith(("http://", "https://")):
            self._set_status("Адрес должен начинаться с http:// или https://")
            return False
        if len(api_token) < 32:
            self._set_status("Токен слишком короткий. Скопируй полный токен с компьютера.")
            return False
        self._server_url, self._api_token = server_url, api_token
        self._settings.setValue("server_url", server_url)
        self._settings.setValue("api_token", api_token)
        self.serverUrlChanged.emit()
        self.apiTokenChanged.emit()
        self.connectServer()
        return True

    @Slot()
    def connectServer(self):
        if not self._server_url or not self._api_token:
            self._set_connected(False)
            self._set_status("Открой настройки и введи адрес и токен Jarvis Core")
            return
        self._set_status("Подключаюсь к Jarvis Core…")
        self._start_worker(ApiWorker("health", self._server_url, self._api_token))

    @Slot(str, result=bool)
    def sendMessage(self, text: str):
        message = str(text).strip()
        if not message:
            return False
        if self._busy:
            self._set_status("Jarvis ещё обрабатывает предыдущий запрос")
            return False
        if not self._connected:
            self._set_status("Сначала подключись к Jarvis Core в настройках")
            return False
        self._messages.append({"role": "user", "content": message})
        self._messages = self._messages[-20:]
        self.messagesChanged.emit()
        self._set_busy(True)
        self._set_status("Jarvis обрабатывает запрос…")
        payload = {"messages": self._messages}
        self._start_worker(ApiWorker("chat", self._server_url, self._api_token, payload))
        return True

    @Slot()
    def loadTodoTasks(self):
        if not self._connected:
            self._set_status("Подключись к Jarvis Core, чтобы открыть задачи")
            return
        self._start_worker(ApiWorker("todo_list", self._server_url, self._api_token))

    @Slot(str)
    def addTodoTask(self, title: str):
        if self._connected and str(title).strip():
            self._start_worker(ApiWorker(
                "todo_action", self._server_url, self._api_token,
                {"action": "add", "title": str(title).strip()},
            ))

    @Slot(str, bool)
    def setTodoTaskCompleted(self, task_id: str, completed: bool):
        if self._connected:
            self._start_worker(ApiWorker(
                "todo_action", self._server_url, self._api_token,
                {"action": "complete", "task_id": str(task_id), "completed": bool(completed)},
            ))

    @Slot(str)
    def removeTodoTask(self, task_id: str):
        if self._connected:
            self._start_worker(ApiWorker(
                "todo_action", self._server_url, self._api_token,
                {"action": "remove", "task_id": str(task_id)},
            ))

    @Slot()
    def clearChat(self):
        self._messages = []
        self.messagesChanged.emit()
        self._set_status("Диалог очищен")

    @Slot(str, bool, str, object)
    def _on_result(self, kind: str, ok: bool, error: str, data: object):
        if kind == "health":
            if ok:
                self._set_connected(True)
                self._model_name = str(data.get("model", "Jarvis Core"))
                self.modelNameChanged.emit()
                self._set_status("Подключено к Jarvis Core")
            else:
                self._set_connected(False)
                self._set_status("Нет подключения: " + error)
        elif kind in ("todo_list", "todo_action"):
            if ok:
                self._todo_tasks = list(data.get("tasks", []))
                self.todoTasksChanged.emit()
                self._set_status("Список задач обновлён")
            else:
                self._set_status("Не удалось обновить задачи: " + error)
        elif kind == "chat":
            self._set_busy(False)
            if ok:
                if data.get("tasks") is not None:
                    self._todo_tasks = list(data.get("tasks", []))
                    self.todoTasksChanged.emit()
                if data.get("todo_open"):
                    self.todoOpenRequested.emit()
                reply = str(data.get("reply", "Ответ пуст"))
                self._model_name = str(data.get("model", self._model_name))
                self.modelNameChanged.emit()
                self._messages.append({"role": "assistant", "content": reply})
                self._messages = self._messages[-20:]
                self.messagesChanged.emit()
                self._set_status("Ответ получен · " + self._model_name)
            else:
                self._messages.append({"role": "assistant", "content": "Ошибка подключения: " + error})
                self._messages = self._messages[-20:]
                self.messagesChanged.emit()
                self._set_status("Ошибка запроса: " + error)
