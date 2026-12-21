"""Adım 6: durum değişince öğrenciye bildirim (e-posta / Telegram), kanal ayarı, test mesajı."""

import json
import os
import threading
from dataclasses import asdict
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

import pytest

from app import config
from tests.conftest import login, register
from tests.test_api import create_app, upload
from tests.test_office import BURO, approved_app
from tests.test_rules import VALID

TOKEN = "123456:SAHTE-token"


def notes(client, h):
    r = client.get("/notifications", headers=h)
    assert r.status_code == 200, r.text
    return r.json()


@pytest.fixture()
def bot(monkeypatch):
    """Yerel sahte Telegram Bot API: gelen istekleri kaydeder; chat_id 999 için 400 döner."""
    calls = []

    class H(BaseHTTPRequestHandler):
        def do_POST(self):
            body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
            calls.append((self.path, body))
            ok = body["chat_id"] != "999"
            res = {"ok": True, "result": {}} if ok else {"ok": False, "description": "Bad Request: chat not found"}
            self.send_response(200 if ok else 400)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(json.dumps(res).encode())

        def log_message(self, *a):
            pass

    srv = HTTPServer(("127.0.0.1", 0), H)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    monkeypatch.setattr(config, "TELEGRAM_BOT_TOKEN", TOKEN)
    monkeypatch.setattr(config, "TELEGRAM_API_URL", f"http://127.0.0.1:{srv.server_port}")
    yield calls
    srv.shutdown()


def test_settings_validation(client):
    h = register(client)
    s = client.get("/notifications/settings", headers=h).json()
    assert s["channel"] == "eposta" and s["email"] == "ogr@test.com" and s["telegram_bot_ready"] is False
    assert client.put("/notifications/settings", json={"channel": "telegram"}, headers=h).status_code == 422
    r = client.put("/notifications/settings", json={"channel": "telegram", "telegram_chat_id": "@kanal"}, headers=h)
    assert r.status_code == 422
    r = client.put("/notifications/settings", json={"channel": "telegram", "telegram_chat_id": " 123456789 "}, headers=h)
    assert r.status_code == 200 and r.json()["telegram_chat_id"] == "123456789"
    assert client.put("/notifications/settings", json={"channel": "sms"}, headers=h).status_code == 422


def test_student_own_upload_not_notified(client):
    h = register(client)
    a = create_app(client, h)
    upload(client, h, a["id"])
    upload(client, h, a["id"])
    n = notes(client, h)  # yalnız sistem içi "başvuru gönderildi"; e-posta gitmez, ikinci yükleme bildirilmez
    assert [x["event"] for x in n] == ["BASVURU_GONDERILDI"] and n[0]["delivery"] == "sistem"


def student_mails() -> list[Path]:
    outbox = Path(os.environ["STAJ_STORAGE_DIR"]) / "outbox"
    return [f for f in outbox.glob("*.eml") if "To: ogr@test.com" in f.read_text()] if outbox.exists() else []


def test_approval_flow_sends_email_notifications(client):
    before = len(student_mails())
    h = register(client)
    hk = login(client, "komisyon@test.com")
    a = approved_app(client, h, hk)
    got = [n for n in notes(client, h) if n["delivery"] != "sistem"]  # "başvuru gönderildi" yalnız sistem içi
    assert [n["event"] for n in got] == ["ONAYLANDI", "ON_DENETIM_UYGUN"]
    assert "doğru olarak onaylanmıştır" in got[0]["body"]
    assert all(n["channel"] == "eposta" and n["delivery"] == "dosya" for n in got)

    client.put("/settings", json={"buro_eposta": BURO}, headers=hk)
    client.post("/batches", json={"application_ids": [a["id"]]}, headers=hk)
    assert notes(client, h)[0]["event"] == "BUROYA_GONDERILDI"

    assert len(student_mails()) == before + 3
    assert notes(client, hk) == []  # komisyon kendine bildirim almaz


def test_failed_audit_lists_rules(client):
    h = register(client)
    a = create_app(client, h)
    upload(client, h, a["id"])
    hk = login(client, "komisyon@test.com")
    fields = asdict(VALID) | {"ogrenci_telefon": None}
    client.post(f"/applications/{a['id']}/audit/manual?yukleme_tarihi=2026-07-01", json=fields, headers=hk)
    n = notes(client, h)[0]
    assert n["event"] == "ON_DENETIM_HATALI"
    assert "eksiklikler tespit edilmiştir" in n["body"] and "\n• 4. " in n["body"]


def test_correction_note_in_message(client):
    h = register(client)
    hk = login(client, "komisyon@test.com")
    a = create_app(client, h)
    upload(client, h, a["id"])
    client.post(f"/applications/{a['id']}/decision", json={"karar": "duzeltme", "aciklama": "Kaşe silik."}, headers=hk)
    n = notes(client, h)[0]
    assert n["event"] == "DUZELTME_ISTENDI" and "Komisyon notu: Kaşe silik." in n["body"]


def test_telegram_delivery(client, bot):
    h = register(client)
    client.put("/notifications/settings", json={"channel": "telegram", "telegram_chat_id": "424242"}, headers=h)
    assert client.get("/notifications/settings", headers=h).json()["telegram_bot_ready"] is True
    hk = login(client, "komisyon@test.com")
    approved_app(client, h, hk)
    path, body = bot[-1]
    assert path == f"/bot{TOKEN}/sendMessage"
    assert body["chat_id"] == "424242" and body["text"].startswith("Staj evraklarınız onaylandı\n\n")
    assert notes(client, h)[0]["delivery"] == "telegram"


def test_telegram_error_recorded_without_token(client, bot):
    h = register(client)
    client.put("/notifications/settings", json={"channel": "telegram", "telegram_chat_id": "999"}, headers=h)
    r = client.post("/notifications/test", headers=h)
    assert r.status_code == 201
    n = r.json()
    assert n["delivery"] == "hata" and "chat not found" in n["error"] and TOKEN not in n["error"]


def test_telegram_without_bot_token_writes_file(client):
    h = register(client)
    client.put("/notifications/settings", json={"channel": "telegram", "telegram_chat_id": "424242"}, headers=h)
    n = client.post("/notifications/test", headers=h).json()
    assert n["event"] == "TEST" and n["delivery"] == "dosya"
    files = sorted((Path(os.environ["STAJ_STORAGE_DIR"]) / "outbox" / "telegram").glob("*.txt"))
    assert files and "chat_id: 424242" in files[-1].read_text()
