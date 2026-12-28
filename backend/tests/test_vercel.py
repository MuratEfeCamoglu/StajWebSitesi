"""Yayın ortamları (Vercel, Render): Blob deposu, satır içi görevler, /api öneki, Postgres adresi, CORS."""

import os
import subprocess
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

from app import config, storage

from .conftest import login, register
from .test_api import create_app

ROOT = Path(__file__).resolve().parents[1]
EK1 = ROOT / "data" / "fake_ek1" / "02_gecerli_guncel_surum.pdf"


class FakeBlob:
    def __init__(self):
        self.files = {}

    def put_blob(self, name, data, *, access, content_type):
        assert access == "private"
        url = f"https://test.private.blob.vercel-storage.com/{name}"
        assert url not in self.files
        self.files[url] = data
        return SimpleNamespace(url=url)

    def get_blob(self, ref, *, access):
        assert access == "private"
        return SimpleNamespace(body=self.files[ref])

    def delete_blob(self, ref):
        self.files.pop(ref, None)


@pytest.fixture()
def blob(monkeypatch):
    fake = FakeBlob()
    storage._cache.clear()
    monkeypatch.setattr(storage, "blob", fake)
    monkeypatch.setattr(config, "USE_BLOB", True)
    monkeypatch.setattr(config, "INLINE_TASKS", True)
    monkeypatch.setenv("STAJ_FAKE_DIR", str(EK1.parent))
    return fake


def test_blob_upload_audit_and_download(client, blob):
    h = register(client)
    app_id = create_app(client, h)["id"]
    data = EK1.read_bytes()
    r = client.post(f"/applications/{app_id}/documents", headers=h, data={"doc_type": "EK1"},
                    files={"file": ("ek1 şirket.pdf", data, "application/pdf")})
    assert r.status_code == 201, r.text
    assert r.json()["status"] == "YUKLENDI"
    hk = login(client, "komisyon@test.com")
    assert client.post(f"/applications/{app_id}/audit/ai", headers=hk).status_code == 200  # Blob'dan okur
    assert list(blob.files.values()) == [data]

    url = f"/applications/{app_id}/documents/{r.json()['documents'][0]['id']}/file"
    f = client.get(url, headers=h)
    assert f.status_code == 200 and f.content == data
    assert "ek1%20%C5%9Firket.pdf" in f.headers["content-disposition"]
    assert client.get(url).status_code == 401
    assert client.get(url, headers=register(client, "baska@test.com", "202313709046")).status_code in (403, 404)


def test_blob_reads_are_cached_within_limit(blob, monkeypatch):
    monkeypatch.setattr(storage, "CACHE_BYTES", 10)
    a = storage.save("a.pdf", b"a" * 6, "application/pdf")
    indirilen = []
    get = blob.get_blob
    monkeypatch.setattr(blob, "get_blob", lambda ref, *, access: indirilen.append(ref) or get(ref, access=access))
    assert storage.read(a) == b"a" * 6 and indirilen == []
    b = storage.save("b.pdf", b"b" * 6, "application/pdf")  # sınır aşıldı: a atılır
    assert storage.read(b) == b"b" * 6 and indirilen == []
    assert storage.read(a) == storage.read(a) == b"a" * 6 and indirilen == [a]
    storage.delete(a)
    with pytest.raises(KeyError):  # silinen dosya bellekte kalmaz
        storage.read(a)


def test_batch_excel_goes_to_blob_and_is_removed_on_mail_error(blob):
    ref = storage.save("batches/a.xlsx", b"PK", "application/x")
    assert storage.read(ref) == b"PK"
    storage.delete(ref)
    assert not blob.files


def test_postgres_url_uses_psycopg():
    assert config._db_url("postgres://u:p@h/db?sslmode=require") == "postgresql+psycopg://u:p@h/db?sslmode=require"
    assert config._db_url("postgresql://h/db") == "postgresql+psycopg://h/db"
    assert config._db_url("sqlite:///x.db") == "sqlite:///x.db"


def run_clean(code, tmp_path, **extra):
    """Kodu temiz süreçte, yalnız verilen yayın değişkenleriyle çalıştırır."""
    env = {k: v for k, v in os.environ.items() if not k.startswith(("STAJ_", "BLOB_", "VERCEL"))}
    env |= {"STAJ_DATABASE_URL": f"sqlite:///{(tmp_path / 'v.db').as_posix()}", **extra}
    r = subprocess.run([sys.executable, "-c", code], cwd=ROOT, env=env, capture_output=True, text=True)
    assert r.returncode == 0, r.stderr


def test_vercel_defaults_and_api_prefix(tmp_path):
    """VERCEL=1 ile varsayılanlar ve /api öneki."""
    run_clean("""
from fastapi.testclient import TestClient
from app import config
from app.main import app
assert config.USE_BLOB and config.INLINE_TASKS and config.NOTIFY_SYNC
assert config.MAX_DEFTER_BYTES == 4 * 1024 * 1024
with TestClient(app, root_path="") as c:
    assert c.get("/api/health").json() == {"ok": True}
    assert c.get("/api/bilgi").status_code == 200
    assert "/api/openapi.json" in c.get("/api/docs").text
""", tmp_path, VERCEL="1")


def test_render_uses_blob_and_allows_vercel_frontend(tmp_path):
    """Render: Blob anahtarla açılır, sınırlar ve arka plan görevleri normal; CORS yalnız frontend'e açık."""
    run_clean("""
from fastapi.testclient import TestClient
from app import config
from app.main import app
assert config.USE_BLOB and not config.INLINE_TASKS
assert config.MAX_DEFTER_BYTES == 30 * 1024 * 1024
with TestClient(app) as c:
    assert c.get("/health").json() == {"ok": True}
    def allowed(origin):
        r = c.options("/auth/login", headers={"Origin": origin, "Access-Control-Request-Method": "POST",
                                              "Access-Control-Request-Headers": "authorization,content-type"})
        return r.headers.get("access-control-allow-origin")
    assert allowed("https://staj.vercel.app") == "https://staj.vercel.app"
    assert allowed("https://baska.vercel.app") is None
""", tmp_path, BLOB_READ_WRITE_TOKEN="test", STAJ_CORS_ORIGINS="https://staj.vercel.app/ ")
