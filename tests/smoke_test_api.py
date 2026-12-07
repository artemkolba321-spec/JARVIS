#!/usr/bin/env python3
"""Local smoke test for the authenticated desktop-to-mobile API."""
from __future__ import annotations

import importlib.util
import json
import sys
import threading
import tempfile
import types
import urllib.error
import urllib.request
from pathlib import Path

server_path = Path(sys.argv[1]).resolve()
fake_tools = types.ModuleType("agent_tools")
fake_tools.agent_chat = lambda messages, llm, workspace: "Jarvis Core API работает."
sys.modules["agent_tools"] = fake_tools

spec = importlib.util.spec_from_file_location("jarvis_remote_api_test", server_path)
module = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = module
assert spec.loader is not None
spec.loader.exec_module(module)

token = "smoke-test-token-12345678901234567890"
cfg = {"llm": {"url": "http://127.0.0.1:11434", "model": "qwen3:8b"}, "personality": "Ты Jarvis."}
workspace = Path.home() / "JarvisWorkspace"
workspace.mkdir(exist_ok=True)
temp_dir = tempfile.TemporaryDirectory()
todo_manager = module.TodoManager(Path(temp_dir.name) / "tasks.json")
server = module.JarvisHTTPServer(
    ("127.0.0.1", 0), module.Handler, token=token, cfg=cfg,
    workspace=workspace, todo_manager=todo_manager,
)
thread = threading.Thread(target=server.serve_forever, daemon=True)
thread.start()
base = f"http://127.0.0.1:{server.server_address[1]}"

try:
    # Unauthorized request must be rejected.
    try:
        urllib.request.urlopen(base + "/v1/health", timeout=3)
        raise AssertionError("Unauthenticated health request unexpectedly succeeded")
    except urllib.error.HTTPError as exc:
        assert exc.code == 401, exc.code

    headers = {"Authorization": f"Bearer {token}", "Accept": "application/json"}
    req = urllib.request.Request(base + "/v1/health", headers=headers)
    with urllib.request.urlopen(req, timeout=3) as response:
        health = json.loads(response.read().decode("utf-8"))
    assert health["ok"] is True
    assert health["model"] == "qwen3:8b"

    payload = json.dumps({"messages": [{"role": "user", "content": "Проверь API"}]}, ensure_ascii=False).encode()
    chat_req = urllib.request.Request(
        base + "/v1/chat", data=payload,
        headers={**headers, "Content-Type": "application/json"}, method="POST"
    )
    with urllib.request.urlopen(chat_req, timeout=3) as response:
        chat = json.loads(response.read().decode("utf-8"))
    assert chat["ok"] is True
    assert chat["reply"] == "Jarvis Core API работает."

    todo_req = urllib.request.Request(base + "/v1/todo", headers=headers)
    with urllib.request.urlopen(todo_req, timeout=3) as response:
        todo = json.loads(response.read().decode("utf-8"))
    assert todo["ok"] is True and todo["tasks"] == []

    add_payload = json.dumps({"action": "add", "title": "Проверить To-Do API"}, ensure_ascii=False).encode()
    add_req = urllib.request.Request(
        base + "/v1/todo", data=add_payload,
        headers={**headers, "Content-Type": "application/json"}, method="POST"
    )
    with urllib.request.urlopen(add_req, timeout=3) as response:
        added = json.loads(response.read().decode("utf-8"))
    assert added["ok"] is True and added["tasks"][0]["title"] == "Проверить To-Do API"

    print("PASS: unauthenticated request rejected")
    print("PASS: authenticated health endpoint")
    print("PASS: authenticated chat endpoint and agent dispatch")
    print("PASS: authenticated To-Do list and add endpoints")
finally:
    server.shutdown()
    server.server_close()
    thread.join(timeout=3)
    temp_dir.cleanup()
