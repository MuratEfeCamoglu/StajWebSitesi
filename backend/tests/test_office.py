"""Adım 5: komisyon kararı, büroya toplu gönderim (Excel + e-posta), okul onay belgesi."""

import email
import email.policy
import io
import os
from dataclasses import asdict
from pathlib import Path

import pymupdf
from openpyxl import load_workbook
from sqlmodel import Session

from app.db import engine
from app.models import Application
from app.routers.office import excel_row
from tests.conftest import login, register
from tests.test_api import PDF, create_app, upload
from tests.test_rules import VALID

BURO = "staj-burosu@ornek.edu.tr"


def approved_app(client, h, hk, ucretli=False):
    a = create_app(client, h, ucretli=ucretli)
    upload(client, h, a["id"])
    r = client.post(f"/applications/{a['id']}/audit/manual?yukleme_tarihi=2027-07-01", json=asdict(VALID), headers=hk)
    assert r.status_code == 200, r.text
    r = client.post(f"/applications/{a['id']}/decision", json={"karar": "onay"}, headers=hk)
    assert r.status_code == 200, r.text
    assert r.json()["status"] == "ONAYLANDI"
    return a


def outbox(to: str = BURO) -> list[Path]:
    """Alıcıya giden .eml dosyaları (öğrenci bildirimleri de outbox'a düşer)."""
    d = Path(os.environ["STAJ_STORAGE_DIR"]) / "outbox"
    files = sorted(d.glob("*.eml")) if d.exists() else []
    return [f for f in files if f"To: {to}" in f.read_text(errors="ignore")]


def test_list_shows_student_and_audit_summary(client):
    h = register(client)
    hk = login(client, "komisyon@test.com")
    a = create_app(client, h)
    upload(client, h, a["id"])
    fields = asdict(VALID) | {"ogrenci_telefon": None}
    client.post(f"/applications/{a['id']}/audit/manual?yukleme_tarihi=2027-07-01", json=fields, headers=hk)
    rows = client.get("/applications", headers=hk).json()
    assert rows[0]["ogrenci"]["ad_soyad"] == "Ayşe Yılmaz"
    assert rows[0]["hatali_maddeler"] and rows[0]["itiraz_sayisi"] == 0
    assert client.get(f"/applications/{a['id']}", headers=h).json()["ogrenci"]["ogrenci_no"] == "202313709045"


def test_only_komisyon_decides(client):
    h = register(client)
    a = create_app(client, h)
    upload(client, h, a["id"])
    assert client.post(f"/applications/{a['id']}/decision", json={"karar": "onay"}, headers=h).status_code == 403


def test_approve_requires_documents(client):
    h = register(client)
    hk = login(client, "komisyon@test.com")
    a = create_app(client, h, ucretli=True)
    upload(client, h, a["id"])
    r = client.post(f"/applications/{a['id']}/decision", json={"karar": "onay"}, headers=hk)
    assert r.status_code == 409 and "EK2" in r.json()["detail"]
    # taslakta (EK-1 yok) de onaylanamaz
    b = create_app(client, h)
    assert client.post(f"/applications/{b['id']}/decision", json={"karar": "onay"}, headers=hk).status_code == 409


def test_correction_request_and_reupload(client):
    h = register(client)
    hk = login(client, "komisyon@test.com")
    a = create_app(client, h)
    upload(client, h, a["id"])
    assert client.post(f"/applications/{a['id']}/decision", json={"karar": "duzeltme"}, headers=hk).status_code == 422
    r = client.post(f"/applications/{a['id']}/decision",
                    json={"karar": "duzeltme", "aciklama": "Firma kaşesi okunmuyor."}, headers=hk)
    assert r.json()["status"] == "DUZELTME_ISTENDI"
    assert "Firma kaşesi okunmuyor." in r.json()["history"][-1]["note"]
    assert upload(client, h, a["id"]).json()["status"] == "YUKLENDI"


def test_documents_locked_after_approval(client):
    h = register(client)
    hk = login(client, "komisyon@test.com")
    a = approved_app(client, h, hk)
    assert upload(client, h, a["id"]).status_code == 409
    # komisyon onayı geri alıp düzeltme isteyebilir
    r = client.post(f"/applications/{a['id']}/decision", json={"karar": "duzeltme", "aciklama": "Tarih"}, headers=hk)
    assert r.json()["status"] == "DUZELTME_ISTENDI"


def test_settings(client):
    hk = login(client, "komisyon@test.com")
    h = register(client)
    assert client.get("/settings", headers=hk).json() == {"buro_eposta": None}
    assert client.put("/settings", json={"buro_eposta": "yanlis"}, headers=hk).status_code == 422
    assert client.put("/settings", json={"buro_eposta": BURO}, headers=h).status_code == 403
    assert client.put("/settings", json={"buro_eposta": BURO}, headers=hk).json()["buro_eposta"] == BURO


def test_batch_requires_recipient_and_approved(client):
    h = register(client)
    hk = login(client, "komisyon@test.com")
    a = approved_app(client, h, hk)
    assert client.post("/batches", json={"application_ids": [a["id"]]}, headers=hk).status_code == 409
    client.put("/settings", json={"buro_eposta": BURO}, headers=hk)
    b = create_app(client, h)
    r = client.post("/batches", json={"application_ids": [a["id"], b["id"]]}, headers=hk)
    assert r.status_code == 409 and str(b["id"]) in r.json()["detail"]
    assert client.post("/batches", json={"application_ids": [999]}, headers=hk).status_code == 404
    assert client.post("/batches", json={"application_ids": []}, headers=hk).status_code == 422


def test_batch_sends_excel_and_moves_status(client):
    hk = login(client, "komisyon@test.com")
    client.put("/settings", json={"buro_eposta": BURO}, headers=hk)
    apps = []
    for i in range(3):
        h = register(client, email=f"ogr{i}@test.com", ogrenci_no=f"20231370904{i}")
        apps.append((h, approved_app(client, h, hk)))
    before = len(outbox())
    ids = [a["id"] for _, a in apps]
    r = client.post("/batches", json={"application_ids": ids}, headers=hk)
    assert r.status_code == 201, r.text
    batch = r.json()
    assert batch["delivery"] == "dosya" and sorted(batch["application_ids"]) == sorted(ids)

    for h, a in apps:
        d = client.get(f"/applications/{a['id']}", headers=h).json()
        assert d["status"] == "BUROYA_GONDERILDI"
        assert f"gönderim #{batch['id']}" in d["history"][-1]["note"]

    mails = outbox()
    assert len(mails) == before + 1
    msg = email.message_from_bytes(mails[-1].read_bytes(), policy=email.policy.default)
    assert msg["To"] == BURO and "3 öğrenci" in msg["Subject"]
    att = next(p for p in msg.walk() if p.get_filename())
    ws = load_workbook(io.BytesIO(att.get_payload(decode=True))).active
    assert ws.max_row == 4
    header = [c.value for c in ws[1]]
    row = dict(zip(header, [c.value for c in ws[2]]))
    assert row["Firma"] == VALID.firma_adi and row["Başlama Tarihi"] == VALID.baslama_tarihi

    # ikinci kez gönderilemez; liste + dosya indirme
    assert client.post("/batches", json={"application_ids": ids[:1]}, headers=hk).status_code == 409
    assert client.get("/batches", headers=hk).json()[0]["id"] == batch["id"]
    f = client.get(f"/batches/{batch['id']}/file", headers=hk)
    assert f.status_code == 200 and f.content[:2] == b"PK"
    assert client.get("/batches", headers=apps[0][0]).status_code == 403


def test_batches_in_same_minute_keep_own_files(client):
    hk = login(client, "komisyon@test.com")
    client.put("/settings", json={"buro_eposta": BURO}, headers=hk)
    batches = []
    for i in range(2):
        h = register(client, email=f"tek{i}@test.com", ogrenci_no=f"20231370905{i}")
        a = approved_app(client, h, hk)
        batches.append(client.post("/batches", json={"application_ids": [a["id"]]}, headers=hk).json())
    files = [client.get(f"/batches/{b['id']}/file", headers=hk).content for b in batches]
    emails = [load_workbook(io.BytesIO(f)).active["K2"].value for f in files]
    assert emails == ["tek0@test.com", "tek1@test.com"]


def test_approval_document_flow(client):
    h = register(client)
    hk = login(client, "komisyon@test.com")
    a = approved_app(client, h, hk)
    files = {"file": ("onay.pdf", PDF, "application/pdf")}
    assert client.post(f"/applications/{a['id']}/approval-document", files=files, headers=hk).status_code == 409
    client.put("/settings", json={"buro_eposta": BURO}, headers=hk)
    client.post("/batches", json={"application_ids": [a["id"]]}, headers=hk)

    assert client.post(f"/applications/{a['id']}/approval-document", files=files, headers=h).status_code == 403
    bad = {"file": ("onay.pdf", b"not a pdf", "application/pdf")}
    assert client.post(f"/applications/{a['id']}/approval-document", files=bad, headers=hk).status_code == 422
    r = client.post(f"/applications/{a['id']}/approval-document", files=files, headers=hk)
    assert r.status_code == 201, r.text
    d = r.json()
    assert d["status"] == "OKUL_ONAYI_VERILDI" and "e-Devlet" in d["history"][-1]["note"]
    doc = next(x for x in d["documents"] if x["doc_type"] == "ONAY_BELGESI")
    assert client.get(f"/applications/{a['id']}/documents/{doc['id']}/file", headers=h).content == PDF
    # öğrenci onay belgesi yükleyemez
    r = client.post(f"/applications/{a['id']}/documents", headers=h, data={"doc_type": "ONAY_BELGESI"}, files=files)
    assert r.status_code == 422


def test_demo_buro_approves_on_send(client, monkeypatch):
    monkeypatch.setenv("STAJ_DEMO_BURO", "1")
    h = register(client)
    hk = login(client, "komisyon@test.com")
    a = approved_app(client, h, hk)
    r = client.post("/batches", json={"application_ids": [a["id"]]}, headers=hk)  # büro e-postası girilmemiş
    assert r.status_code == 201, r.text
    d = client.get(f"/applications/{a['id']}", headers=h).json()
    assert [x["new_status"] for x in d["history"][-2:]] == ["BUROYA_GONDERILDI", "OKUL_ONAYI_VERILDI"]
    doc = next(x for x in d["documents"] if x["doc_type"] == "ONAY_BELGESI")
    pdf = client.get(f"/applications/{a['id']}/documents/{doc['id']}/file", headers=h).content
    with pymupdf.open(stream=pdf) as p:
        text = p[0].get_text()
    assert "Ayşe Yılmaz" in text and "DEMO" in text


def test_excel_without_audit_uses_application(client):
    """Komisyon denetlemeden onaylarsa firma ve tarihler başvurudan gelir; TC yalnız EK-1'den okunur."""
    h = register(client)
    hk = login(client, "komisyon@test.com")
    a = create_app(client, h)
    upload(client, h, a["id"])
    client.post(f"/applications/{a['id']}/decision", json={"karar": "onay"}, headers=hk)
    with Session(engine) as s:
        app = s.get(Application, a["id"])
        row = excel_row(s, app)
        assert row.firma == app.firma_adi != "" and row.tc_kimlik == ""
        assert row.baslama == f"{app.baslama_tarihi:%d.%m.%Y}"
