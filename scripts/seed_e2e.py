"""Dựng cơ sở dữ liệu riêng để thử giao diện: var/e2e.db. Không đụng tới cơ sở dữ liệu chính.

Mật khẩu ngẫu nhiên, ghi ở var/e2e-accounts.json (không vào git).
Chạy: python scripts/seed_e2e.py, rồi đặt DATABASE_URL=sqlite:///var/e2e.db và chạy manage.py run.
"""
import json
import os
import secrets
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.stdout.reconfigure(encoding="utf-8")
sys.path[:0] = [str(ROOT), str(ROOT / "backend")]
db_file = ROOT / "var" / "e2e.db"
if db_file.exists():
    print("var/e2e.db đã có, giữ nguyên. Tự xóa file này nếu muốn dựng lại.")
    raise SystemExit(0)
db_file.parent.mkdir(exist_ok=True)
os.environ["DATABASE_URL"] = f"sqlite:///{db_file.as_posix()}"

import manage  # noqa: E402
from app.db import session_factory  # noqa: E402
from app.models import Assignment  # noqa: E402
from app.services import cases, core  # noqa: E402

manage.migrate()
accounts = {}
with session_factory()() as db:
    cases.import_dataset(db, None, ["SME0007", "SME0009", "SME1091", "SME1332"])
    for name, role, smes in (("admin.thu", "ADMIN", []), ("rm.thu", "RM", ["SME0007", "SME0009", "SME1091", "SME1332"]),
                             ("duyet.thu", "REVIEWER", ["SME0007", "SME0009", "SME1091", "SME1332"]), ("sme.thu", "SME", ["SME1091"])):
        accounts[name] = secrets.token_urlsafe(12)
        u = core.create_user(db, None, name, f"Tài khoản thử {role}", role, accounts[name])
        u.must_change_password = False
        db.add_all(Assignment(user_id=u.id, sme_id=s) for s in smes)
    db.commit()
(ROOT / "var" / "e2e-accounts.json").write_text(json.dumps(accounts, indent=1), encoding="utf-8")
print("Đã dựng var/e2e.db và var/e2e-accounts.json")