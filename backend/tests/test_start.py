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


def test_backup_and_restore_round_trip(tmp_path, monkeypatch):
    """Vận hành 23/12/2026: sao lưu nóng, chặn khôi phục khi web chạy, từ chối file hỏng, khôi phục giữ nguyên dữ liệu."""
    import sqlite3
    db = tmp_path / "app.db"
    con = sqlite3.connect(db)
    con.executescript("PRAGMA journal_mode=WAL; CREATE TABLE alembic_version (version_num TEXT); INSERT INTO alembic_version VALUES ('0003');"
                      "CREATE TABLE t (x INTEGER); INSERT INTO t VALUES (1), (2);")
    con.commit()
    monkeypatch.setattr(manage, "_sqlite_path", lambda: db)
    monkeypatch.setattr(manage, "migrate", lambda: None)
    copy = manage.backup(str(tmp_path / "bk.db"))
    assert not (tmp_path / "bk.db.tmp").exists()
    con.execute("INSERT INTO t VALUES (3)")
    con.commit()
    con.close()
    assert sorted(p.name for p in tmp_path.iterdir() if p.name.startswith("bk")) == ["bk.db"]  # không kèm -wal/-shm
    with pytest.raises(SystemExit):
        manage.backup(str(copy))  # không ghi đè bản sao đã có
    monkeypatch.setattr(manage, "is_ours", lambda p: True)
    with pytest.raises(SystemExit, match="Web đang chạy"):
        manage.restore(str(copy))
    monkeypatch.setattr(manage, "is_ours", lambda p: False)
    bad = tmp_path / "hong.db"
    bad.write_bytes(b"khong phai db")
    with pytest.raises(SystemExit, match="không phải cơ sở dữ liệu"):
        manage.restore(str(bad))
    assert manage.restore(str(copy)) == 0
    con = sqlite3.connect(db)
    assert [r[0] for r in con.execute("SELECT x FROM t ORDER BY x")] == [1, 2]
    con.close()
    assert any(p.name.startswith("app-truoc-khoi-phuc-") for p in tmp_path.iterdir())


def test_restore_refuses_database_in_use_and_parses_sqlite_urls(tmp_path, monkeypatch):
    """Kiểm định độc lập: web chạy ở cổng lạ không bị phát hiện qua cổng; khóa ghi trên CSDL phải chặn khôi phục."""
    import sqlite3
    from app.config import Settings
    db = tmp_path / "app.db"
    con = sqlite3.connect(db)
    con.executescript("CREATE TABLE alembic_version (version_num TEXT); INSERT INTO alembic_version VALUES ('0003'); CREATE TABLE t (x INTEGER);")
    con.commit()
    copy = tmp_path / "bk.db"
    sqlite3.connect(db).backup(c2 := sqlite3.connect(copy))
    c2.close()
    monkeypatch.setattr(manage, "_sqlite_path", lambda: db)
    monkeypatch.setattr(manage, "migrate", lambda: None)
    monkeypatch.setattr(manage, "is_ours", lambda p: False)
    con.execute("BEGIN IMMEDIATE")  # Một tiến trình khác đang ghi
    with pytest.raises(SystemExit, match="đang được một tiến trình khác dùng"):
        manage.restore(str(copy))
    con.rollback()
    con.close()
    monkeypatch.undo()
    for url, path in ((f"sqlite:///{db.as_posix()}?check_same_thread=false", db), (f"sqlite+pysqlite:///{db.as_posix()}", db)):
        monkeypatch.setattr("app.config.get_settings", lambda u=url: Settings(_env_file=None, database_url=u))
        assert manage._sqlite_path() == path
    monkeypatch.setattr("app.config.get_settings", lambda: Settings(_env_file=None, database_url="postgresql+psycopg://u:p@h/db"))
    with pytest.raises(SystemExit, match="chỉ dành cho SQLite"):
        manage._sqlite_path()

