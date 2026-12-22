import shutil
import sys
from datetime import date, timedelta
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import sessionmaker

ROOT = Path(__file__).resolve().parents[2]
sys.dont_write_bytecode = True
sys.path.insert(0, str(ROOT / "backend"))

from app import db as dbmod  # noqa: E402
from app.config import Settings, get_settings  # noqa: E402
from app.main import app  # noqa: E402
from app.services import cases, core  # noqa: E402
from app.services.dataset_reader import DatasetReader, find_dataset  # noqa: E402

PASSWORD = "Kiem-thu-8d2f!x"
CONTROL = ["SME0007", "SME0009", "SME1091", "SME1332"]


@pytest.fixture(scope="session")
def dataset():
    base = find_dataset(ROOT)
    if base is None:
        pytest.skip("Không có dataset của ban tổ chức trên máy này")
    return DatasetReader(base)


@pytest.fixture(scope="session")
def products(dataset):
    return dataset.products()


@pytest.fixture(scope="session")
def snapshots(dataset):
    return dict(dataset.snapshots(set(CONTROL)))


@pytest.fixture(scope="session")
def template_db(tmp_path_factory, dataset):
    """Dựng một lần bằng migration thật của dự án, mỗi kiểm thử dùng một bản sao riêng."""
    from alembic import command
    from alembic.config import Config
    from app.models import Assignment
    path = tmp_path_factory.mktemp("db") / "goc.db"
    url = f"sqlite:///{path.as_posix()}"
    cfg = Config()
    cfg.set_main_option("script_location", str(ROOT / "backend" / "alembic"))
    cfg.attributes["url"] = url
    command.upgrade(cfg, "head")
    engine = dbmod.make_engine(url)
    users = {}
    with sessionmaker(engine, expire_on_commit=False)() as db:
        cases.import_dataset(db, None, CONTROL)
        for name, role in (("admin", "ADMIN"), ("rm1", "RM"), ("rm2", "RM"), ("duyet1", "REVIEWER"), ("duyet2", "REVIEWER"), ("sme1", "SME")):
            u = core.create_user(db, None, name, name.upper(), role, PASSWORD)
            u.must_change_password = False
            users[name] = u.id
        for name in ("rm1", "duyet1", "duyet2"):
            for sid in CONTROL:
                db.add(Assignment(user_id=users[name], sme_id=sid))
        db.add(Assignment(user_id=users["sme1"], sme_id="SME1091"))
        db.commit()
    with engine.connect() as conn:
        conn.exec_driver_sql("PRAGMA wal_checkpoint(TRUNCATE)")
    engine.dispose()
    return path, users


@pytest.fixture
def factory(tmp_path, monkeypatch, template_db):
    shutil.copyfile(template_db[0], tmp_path / "t.db")
    engine = dbmod.make_engine(f"sqlite:///{(tmp_path / 't.db').as_posix()}")
    f = sessionmaker(engine, expire_on_commit=False)
    dbmod.set_factory(f)
    monkeypatch.setattr("app.api.routes.get_settings", lambda: Settings(_env_file=None, ai_api_key=""))
    yield f
    dbmod.set_factory(None)
    engine.dispose()
    get_settings.cache_clear()

class Client(TestClient):
    csrf = ""

    def request(self, method, url, **kw):
        headers = dict(kw.pop("headers", None) or {})
        headers.setdefault("X-CSRF-Token", self.csrf)
        return super().request(method, url, headers=headers, **kw)


@pytest.fixture
def world(factory, template_db):
    """Bốn vai trò và bốn hồ sơ kiểm soát. rm2 không được phân công hồ sơ nào."""
    users = template_db[1]

    def login(name):
        c = Client(app)
        r = c.post("/api/v1/auth/login", json={"username": name, "password": PASSWORD})
        assert r.status_code == 200, r.text
        c.csrf = r.json()["csrf"]
        return c

    login.users, login.factory = users, factory
    return login


def give_consent(client, sme_id, days=365, start=None):
    start = start or date.today()
    r = client.post(f"/api/v1/smes/{sme_id}/consents", json={"granted_on": start.isoformat(), "expires_on": (start + timedelta(days=days)).isoformat(),
                                                            "evidence_ref": "BB-TEST-01"})
    assert r.status_code == 201, r.text
    return r.json()


def assess(client, sme_id, **body):
    r = client.post(f"/api/v1/smes/{sme_id}/assessments", json=body)
    assert r.status_code == 201, r.text
    return client.get(f"/api/v1/assessments/{r.json()['id']}").json()
