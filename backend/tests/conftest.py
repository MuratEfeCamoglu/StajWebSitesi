import os
import tempfile

import pytest

_tmp = tempfile.mkdtemp(prefix="staj-test-")
# STAJ_TEST_DATABASE_URL: testleri boş bir Postgres üzerinde koşmak için (tablolar her testte silinir!)
os.environ["STAJ_DATABASE_URL"] = os.getenv("STAJ_TEST_DATABASE_URL") or f"sqlite:///{_tmp}/test.db"
os.environ["STAJ_STORAGE_DIR"] = f"{_tmp}/storage"
os.environ["STAJ_LLM_PROVIDER"] = "fake"
os.environ["STAJ_AI_AUTO"] = "0"  # açan testler monkeypatch ile açar
os.environ["STAJ_NOTIFY_SYNC"] = "1"

from fastapi.testclient import TestClient  # noqa: E402
from sqlmodel import Session, SQLModel  # noqa: E402

from app.auth import hash_password  # noqa: E402
from app.db import engine, init_db  # noqa: E402
from app.main import app  # noqa: E402
from app.models import Role, User  # noqa: E402


@pytest.fixture()
def client():
    SQLModel.metadata.drop_all(engine)
    init_db()
    with Session(engine) as s:
        s.add(User(email="komisyon@test.com", password_hash=hash_password("demo1234"),
                   ad_soyad="Komisyon", role=Role.KOMISYON))
        s.commit()
    with TestClient(app) as c:
        yield c


def login(client, email, password="demo1234"):
    r = client.post("/auth/login", json={"email": email, "password": password})
    assert r.status_code == 200, r.text
    return {"Authorization": f"Bearer {r.json()['token']}"}


def register(client, email="ogr@test.com", ogrenci_no="202313709045"):
    r = client.post("/auth/register", json={
        "email": email, "password": "parola123", "ad_soyad": "Ayşe Yılmaz",
        "ogrenci_no": ogrenci_no, "kvkk_onay": True,
    })
    assert r.status_code == 201, r.text
    return {"Authorization": f"Bearer {r.json()['token']}"}
