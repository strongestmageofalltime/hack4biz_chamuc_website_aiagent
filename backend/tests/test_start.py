"""Lệnh start mà MO_WEB.bat gọi: chưa có tài khoản, cổng bận, đã chạy sẵn."""
import http.server
import json
import socket
import threading

import manage
import pytest
from app.models import User
from sqlalchemy import select


@pytest.fixture
def quiet(factory, monkeypatch):
    calls = {}
    monkeypatch.setattr(manage, "migrate", lambda: None)
    monkeypatch.setattr(manage, "spawn", lambda port: calls.update(port=port))
    monkeypatch.setattr(manage, "is_ours", lambda p: calls.get("port") == p)
    return calls


def test_no_account_asks_until_valid_then_starts(quiet, factory, monkeypatch):
    with factory() as db:
        for u in db.scalars(select(User).where(User.role == "ADMIN")):
            u.role = "RM"
        db.commit()
    names = iter(["", "Chủ", "chu.web", "Chủ Web"])
    monkeypatch.setattr("builtins.input", lambda _: next(names))
    monkeypatch.setattr(manage.getpass, "getpass", lambda _: "Mat-khau-thu-91x!")
    assert manage.start(False) == 0
    with factory() as db:
        assert db.scalars(select(User.username).where(User.role == "ADMIN")).all() == ["chu.web"]
    assert quiet["port"] in manage.PORTS


def test_busy_port_moves_to_next(quiet, monkeypatch):
    with socket.socket() as busy, socket.socket() as probe:
        busy.bind(("127.0.0.1", 0))
        busy.listen()
        probe.bind(("127.0.0.1", 0))
        free = probe.getsockname()[1]
        probe.close()
        taken = busy.getsockname()[1]
        monkeypatch.setattr(manage, "PORTS", [taken, free])
        assert manage.start(False) == 0 and quiet["port"] == free
        quiet.clear()
        monkeypatch.setattr(manage, "PORTS", [taken])
        assert manage.start(False) == 1


@pytest.mark.parametrize("body,ours", [({"status": "ok", "app": "capitalflow-ai"}, True), ({"status": "ok"}, False), ([], False)])
def test_only_reuses_our_own_server(body, ours):
    class H(http.server.BaseHTTPRequestHandler):
        def do_GET(self):
            self.send_response(200)
            self.end_headers()
            self.wfile.write(json.dumps(body).encode())

        def log_message(self, *_):
            pass
    s = http.server.HTTPServer(("127.0.0.1", 0), H)
    threading.Thread(target=s.serve_forever, daemon=True).start()
    try:
        assert manage.is_ours(s.server_port) is ours
    finally:
        s.shutdown()
        s.server_close()


def test_log_keeps_error_type_but_not_content():
    import logging
    import sys
    secret = "Công ty Bí Mật 0123456789"
    try:
        raise ValueError(secret)
    except ValueError:
        record = logging.LogRecord("x", logging.ERROR, "f", 1, "dung vi loi", None, sys.exc_info())
    text = manage.SafeFormatter("%(message)s").format(record)
    assert "ValueError" in text and "test_start.py" in text and "Bí Mật" not in text
