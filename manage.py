"""Lệnh quản lý CapitalFlow AI.

    python manage.py migrate                    tạo hoặc nâng cấp cơ sở dữ liệu
    python manage.py create-admin               tạo quản trị viên, hỏi mật khẩu
    python manage.py import-dataset [SME0009 …] nạp dữ liệu giả lập (bỏ trống mã = toàn bộ)
    python manage.py run [--port 8000]          chạy ứng dụng
    python manage.py start                      chạy ngầm và mở trình duyệt (MO_WEB.bat gọi lệnh này)
    python manage.py stop                       tắt web chạy ngầm (TAT_WEB.bat gọi lệnh này)
    python manage.py backup [--out file.db]     sao lưu nóng cơ sở dữ liệu SQLite, kiểm toàn vẹn bản sao
    python manage.py restore file.db            khôi phục từ bản sao (web phải tắt; bản hiện tại được sao lưu trước)
"""
import argparse
import faulthandler
import getpass
import http.client
import json
import logging
import logging.handlers
import os
import signal
import socket
import subprocess
import sys
import time
import traceback
import webbrowser
from pathlib import Path

ROOT = Path(__file__).resolve().parent
PORTS = range(8000, 8011)
LOG_DIR = ROOT / "var" / "log"
sys.path.insert(0, str(ROOT / "backend"))


def migrate() -> None:
    from alembic import command
    from alembic.config import Config
    cfg = Config()
    cfg.set_main_option("script_location", str(ROOT / "backend" / "alembic"))
    command.upgrade(cfg, "head")


def _sqlite_path() -> Path:
    from app.config import get_settings
    from sqlalchemy.engine import make_url
    url = make_url(get_settings().db_url)
    if url.get_backend_name() != "sqlite" or not url.database or url.database == ":memory:":
        raise SystemExit("Lệnh này chỉ dành cho SQLite có file. Với PostgreSQL dùng pg_dump / pg_restore (xem docs/09-operations/RUNBOOK.md)")
    return Path(url.database)


def _check_copy(path: Path) -> str:
    import hashlib
    import sqlite3
    con = sqlite3.connect(f"file:{path.as_posix()}?mode=ro", uri=True)
    try:
        ok = con.execute("PRAGMA integrity_check").fetchone()[0]
        head = con.execute("SELECT version_num FROM alembic_version").fetchone()
    except sqlite3.DatabaseError as exc:
        raise SystemExit(f"{path.name} không phải cơ sở dữ liệu CapitalFlow hợp lệ ({exc})") from None
    finally:
        con.close()
    if ok != "ok":
        raise SystemExit(f"Bản sao hỏng: {ok}")
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    return f"toàn vẹn ok, phiên bản cấu trúc {head[0] if head else '?'}, sha256 {digest[:16]}…"


def backup(out: str | None) -> Path:
    """Sao lưu bằng API backup của SQLite: chạy được khi web đang mở, không khóa người dùng."""
    import sqlite3
    src = _sqlite_path()
    if not src.exists():
        raise SystemExit(f"Không thấy cơ sở dữ liệu {src}")
    dest = Path(out) if out else ROOT / "var" / "backups" / f"capitalflow-{time.strftime('%Y%m%d-%H%M%S')}.db"
    dest.parent.mkdir(parents=True, exist_ok=True)
    if dest.exists():
        raise SystemExit(f"{dest} đã có, chọn tên khác")
    tmp = dest.with_name(dest.name + ".tmp")
    tmp.unlink(missing_ok=True)
    a, b = sqlite3.connect(src), sqlite3.connect(tmp)
    try:
        a.backup(b)
        # Bản sao là một file duy nhất, không kèm -wal/-shm, để chép đi nơi khác được ngay
        b.execute("PRAGMA journal_mode=DELETE")
    except BaseException:
        b.close()
        tmp.unlink(missing_ok=True)
        raise
    finally:
        b.close()
        a.close()
    _check_copy(tmp)
    os.replace(tmp, dest)  # Chỉ có file đích khi bản sao đã đầy đủ và kiểm xong
    print(f"Đã sao lưu {src.name} → {dest} ({dest.stat().st_size // 1024} KB, {_check_copy(dest)})")
    return dest


def restore(file: str) -> int:
    """Ghi bản sao vào CSDL bằng API backup của SQLite, trong khóa ghi độc quyền: tiến trình nào đang dùng CSDL thì dừng lại, không ghi đè file."""
    import sqlite3
    src, dest = Path(file), _sqlite_path()
    if not src.exists():
        raise SystemExit(f"Không thấy {src}")
    if any(is_ours(p) for p in PORTS):
        raise SystemExit("Web đang chạy. Tắt web (TAT_WEB.bat hoặc manage.py stop) rồi khôi phục")
    print("Bản sao:", _check_copy(src))
    if dest.exists():
        backup(str(dest.with_name(dest.stem + f"-truoc-khoi-phuc-{time.strftime('%Y%m%d-%H%M%S')}.db")))
    a, b = sqlite3.connect(f"file:{src.as_posix()}?mode=ro", uri=True), sqlite3.connect(dest, timeout=2, isolation_level=None)
    try:
        try:
            b.execute("BEGIN EXCLUSIVE")
            b.execute("ROLLBACK")
        except sqlite3.OperationalError:
            raise SystemExit("Cơ sở dữ liệu đang được một tiến trình khác dùng (web chạy ở cổng khác?). Tắt hết rồi khôi phục") from None
        a.backup(b)
    finally:
        b.close()
        a.close()
    migrate()
    print(f"Đã khôi phục {dest} từ {src}. Chạy lại web để dùng.")
    return 0


def create_admin(db) -> int:
    from app.services import core
    username = input("Tự đặt tên đăng nhập, ví dụ admin: ").strip()
    full_name = input("Họ tên của bạn: ").strip()
    password = getpass.getpass("Tự đặt mật khẩu, từ 12 ký tự (gõ sẽ không hiện chữ): ")
    if password != getpass.getpass("Nhập lại mật khẩu: "):
        print("Hai lần nhập không giống nhau.")
        return 1
    user = core.create_user(db, None, username, full_name, "ADMIN", password)
    user.must_change_password = False
    db.commit()
    print("Đã tạo quản trị viên", user.username)
    return 0


def health(port: int) -> dict | None:
    """Câu trả lời của CapitalFlow AI ở cổng này, None nếu không phải. Gọi thẳng, không qua proxy của Windows."""
    conn = http.client.HTTPConnection("127.0.0.1", port, timeout=2)
    try:
        conn.request("GET", "/api/v1/health")
        body = json.loads(conn.getresponse().read())
        return body if body.get("app") == "capitalflow-ai" else None
    except (OSError, ValueError, AttributeError, http.client.HTTPException):
        return None
    finally:
        conn.close()


def is_ours(port: int) -> bool:
    return health(port) is not None


def is_free(port: int) -> bool:
    with socket.socket() as s:
        if hasattr(socket, "SO_EXCLUSIVEADDRUSE"):
            s.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
        try:
            s.bind(("127.0.0.1", port))
            return True
        except OSError:
            return False


def start(browser: bool) -> int:
    """Dành cho người bấm đúp MO_WEB.bat. Không tắt chương trình khác đang giữ cổng, chỉ đổi cổng."""
    def show(port: int) -> None:
        url = f"http://127.0.0.1:{port}"
        print(f"\n  Web đang chạy tại: {url}\n", flush=True)
        if browser and not webbrowser.open(url):
            print("  Không tự mở được trình duyệt. Hãy mở trình duyệt và gõ địa chỉ trên.", flush=True)

    running = next((p for p in PORTS if is_ours(p)), None)
    if running:
        print("  CapitalFlow AI đã chạy sẵn.")
        show(running)
        return 0
    port = next((p for p in PORTS if is_free(p)), None)
    if port is None:
        print(f"  Các cổng từ {PORTS[0]} đến {PORTS[-1]} đều đang bận. Khởi động lại máy rồi thử lại.")
        return 1

    print("  Đang khởi động, chờ vài giây...", flush=True)
    migrate()
    from sqlalchemy import select
    from app.db import session_factory
    from app.models import Product, User
    from app.services import cases, core
    with session_factory()() as db:
        if db.scalar(select(Product.id).limit(1)) is None:
            try:
                print("  Nạp dữ liệu giả lập lần đầu...", flush=True)
                cases.import_dataset(db, None, None)
                db.commit()
            except core.AppError as exc:
                db.rollback()
                print("  Chưa nạp được dữ liệu:", exc.message)
        while db.scalar(select(User.id).where(User.role == "ADMIN").limit(1)) is None:
            print("\n  Chưa có tài khoản quản trị. Hãy tự đặt tên và mật khẩu.\n", flush=True)
            try:
                create_admin(db)
            except core.AppError as exc:
                db.rollback()
                print("Lỗi:", exc.message, "Hãy nhập lại.")

    child = spawn(port)
    for _ in range(80):
        if is_ours(port):
            show(port)
            print("  Web chạy ngầm, đóng cửa sổ này cũng không sao. Muốn tắt web: bấm đúp TAT_WEB.bat.", flush=True)
            return 0
        if child.poll() is not None:
            break
        time.sleep(0.5)
    print(f"  Web không khởi động được. Chi tiết trong file: {LOG_DIR / 'web.log'}")
    return 1


def spawn(port: int) -> subprocess.Popen:
    """Chạy máy chủ tách khỏi cửa sổ và khỏi chương trình đã mở nó."""
    cmd = [sys.executable, "-B", str(ROOT / "manage.py"), "serve", "--port", str(port)]
    kw = {"cwd": ROOT, "stdin": subprocess.DEVNULL, "stdout": subprocess.DEVNULL, "stderr": subprocess.DEVNULL, "close_fds": True}
    if sys.platform != "win32":
        return subprocess.Popen(cmd, start_new_session=True, **kw)
    flags = subprocess.CREATE_NO_WINDOW | subprocess.CREATE_NEW_PROCESS_GROUP
    try:
        return subprocess.Popen(cmd, creationflags=flags | subprocess.CREATE_BREAKAWAY_FROM_JOB, **kw)
    except PermissionError:  # Chương trình mở nó không cho tách nhóm
        return subprocess.Popen(cmd, creationflags=flags, **kw)


class SafeFormatter(logging.Formatter):
    """Ghi loại lỗi và vị trí trong mã, bỏ nội dung lỗi vì có thể chứa dữ liệu khách hàng."""

    def formatException(self, info) -> str:
        return "".join(traceback.format_tb(info[2])) + info[0].__name__


def serve(port: int) -> int:
    """Máy chủ chạy ngầm. Có dòng 'bat dau' mà không có dòng 'dung' nghĩa là bị tắt ngang từ bên ngoài."""
    LOG_DIR.mkdir(parents=True, exist_ok=True)
    handler = logging.handlers.RotatingFileHandler(LOG_DIR / "web.log", maxBytes=1_000_000, backupCount=3, encoding="utf-8")
    handler.setFormatter(SafeFormatter("%(asctime)s %(levelname)s %(name)s %(message)s"))
    logging.basicConfig(level=logging.WARNING, handlers=[handler])
    log = logging.getLogger("capitalflow.web")
    log.setLevel(logging.INFO)
    with open(LOG_DIR / "sap.log", "a", encoding="utf-8") as crash:
        faulthandler.enable(crash)  # Lỗi sập ở tầng thấp, Python không kịp ghi
        log.info("bat dau pid=%s cong=%s", os.getpid(), port)
        try:
            import uvicorn
            uvicorn.run("app.main:app", host="127.0.0.1", port=port, app_dir=str(ROOT / "backend"), log_config=None, access_log=False)
            log.info("dung binh thuong pid=%s", os.getpid())
            return 0
        except SystemExit as exc:
            log.error("dung, ma thoat %s", exc.code)
            raise
        except BaseException:
            log.exception("dung vi loi")
            return 1
        finally:
            faulthandler.disable()


def stop() -> int:
    """Chỉ tắt tiến trình tự nhận là CapitalFlow AI trên máy này."""
    found = [h for h in (health(p) for p in PORTS) if h]
    if not found:
        print("  Web đang tắt sẵn.")
        return 0
    for h in found:
        if not isinstance(h.get("pid"), int):
            print("  Web đang chạy bằng bản cũ. Đóng cửa sổ đen CapitalFlow AI để tắt.")
            return 1
        LOG_DIR.mkdir(parents=True, exist_ok=True)
        with open(LOG_DIR / "web.log", "a", encoding="utf-8") as f:
            f.write(f"{time.strftime('%Y-%m-%d %H:%M:%S')} INFO TAT_WEB tat pid={h['pid']}\n")
        os.kill(h["pid"], signal.SIGTERM)
    print("  Đã tắt web.")
    return 0

def main() -> int:
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("migrate")
    sub.add_parser("create-admin")
    sub.add_parser("import-dataset").add_argument("ids", nargs="*")
    run = sub.add_parser("run")
    run.add_argument("--port", type=int, default=8000)
    begin = sub.add_parser("start")
    begin.add_argument("--no-browser", action="store_true")
    begin.add_argument("--port", type=int, default=8000)
    sub.add_parser("serve").add_argument("--port", type=int, required=True)
    sub.add_parser("stop").add_argument("--port", type=int, default=8000)
    sub.add_parser("backup").add_argument("--out")
    sub.add_parser("restore").add_argument("file")
    args = ap.parse_args()

    if args.cmd == "backup":
        backup(args.out)
        return 0
    if args.cmd == "restore":
        return restore(args.file)

    if args.cmd == "migrate":
        migrate()
        print("Đã cập nhật cơ sở dữ liệu.")
        return 0
    if args.cmd in ("start", "stop"):
        global PORTS
        PORTS = range(args.port, args.port + 11)
    if args.cmd == "stop":
        return stop()
    if args.cmd == "serve":
        return serve(args.port)
    if args.cmd == "start":
        try:
            return start(not args.no_browser)
        except KeyboardInterrupt:
            return 0
        except EOFError:
            print("\n  Chưa nhập xong tài khoản nên chưa mở được web.")
        except ModuleNotFoundError as exc:
            print(f"\n  Thiếu thư viện {exc.name}. Chạy: .venv\\Scripts\\python -m pip install -r requirements.txt")
        except Exception as exc:
            print(f"\n  Không khởi động được: {type(exc).__name__}: {exc}")
        return 1
    if args.cmd == "run":
        import uvicorn
        migrate()
        uvicorn.run("app.main:app", host="127.0.0.1", port=args.port, app_dir=str(ROOT / "backend"))
        return 0

    from app.db import session_factory
    from app.services import cases, core
    try:
        with session_factory()() as db:
            if args.cmd == "create-admin":
                return create_admin(db)
            out = cases.import_dataset(db, None, args.ids or None)
            db.commit()
            print(f"Đã nạp {out['smes']} hồ sơ giả lập và {out['products']} sản phẩm. Không thấy: {out['missing'] or 'không có'}")
    except core.AppError as exc:
        print("Lỗi:", exc.message)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
