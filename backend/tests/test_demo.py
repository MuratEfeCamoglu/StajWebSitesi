"""Demo öğrenci: dolu form + tek istekle hazır belgeler."""

from pathlib import Path

import pymupdf
import pytest
from sqlmodel import Session, select

from app.auth import hash_password
from app.db import engine
from app.demo import DEMO_OGRENCI, TC
from app.models import Application, AuditRun, Batch, Document, Notification, Role, StatusHistory, Transfer, User
from tests.conftest import login, register
from tests.test_api import create_app, kimlik
from tests.test_formlar import pdf_text


@pytest.fixture()
def h(client, monkeypatch):
    monkeypatch.setenv("STAJ_LLM_PROVIDER", "fake")
    monkeypatch.setenv("STAJ_DEMO_TODAY", "2027-06-01")
    monkeypatch.setenv("STAJ_DEMO_BURO", "1")
    with Session(engine) as s:
        s.add(User(email=DEMO_OGRENCI, password_hash=hash_password("demo1234"), ad_soyad="Demo Öğrenci",
                   role=Role.OGRENCI, ogrenci_no="202313709001"))
        s.commit()
    return login(client, DEMO_OGRENCI)


def demo_belge(client, h, app_id):
    return client.post(f"/applications/{app_id}/demo-belgeler", headers=h)


@pytest.mark.parametrize("ucretli", [True, False])
def test_form_is_prefilled_and_saves(client, h, ucretli):
    a = create_app(client, h, ucretli=ucretli, password="demo1234")
    veri = client.get(f"/applications/{a['id']}/form", headers=h).json()["veri"]
    r = client.put(f"/applications/{a['id']}/form", json={**veri, "tc_kimlik_no": TC}, headers=h)
    assert r.status_code == 200, r.text
    assert "Hüseyin Güneş" in pdf_text(client, h, a["id"], "EK1")
    docs = demo_belge(client, h, a["id"]).json()["documents"]
    assert len(docs) == (3 if ucretli else 1)  # formdan eklenen Excel tekrarlanmaz


@pytest.mark.parametrize(("ucretli", "turler"), [(True, {"EK1", "EK2", "EXCEL"}), (False, {"EK1"})])
def test_demo_documents_to_logbook(client, h, ucretli, turler):
    a = client.post("/applications", headers=h, json={  # frontend/src/lib/demo.ts ile aynı
        "donem": "2026-27", "ucretli": ucretli, "firma_adi": "Örnek Yazılım Teknolojileri A.Ş.",
        "baslama_tarihi": "2027-08-02", "bitis_tarihi": "2027-08-27", "dogrulama": kimlik(client, h, "demo1234", TC)}).json()
    r = demo_belge(client, h, a["id"])
    assert r.status_code == 201, r.text
    b = client.get(f"/applications/{a['id']}", headers=h).json()
    assert {d["doc_type"] for d in b["documents"]} == turler and b["eksik_belgeler"] == []
    assert b["status"] == "YUKLENDI" and b["son_denetim"] is None

    k = login(client, "komisyon@test.com")
    run = client.post(f"/applications/{a['id']}/audit/ai", headers=k).json()
    marks = {r["rule_no"]: r["verdict"] for r in run["results"]}
    assert run["overall"] == "uygun" and marks[19] == marks[20] == marks[22] == "doğru"
    assert client.post(f"/applications/{a['id']}/decision", json={"karar": "onay"}, headers=k).status_code == 200
    assert demo_belge(client, h, a["id"]).status_code == 409
    assert client.post("/batches", json={"application_ids": [a["id"]]}, headers=k).status_code == 201
    r = demo_belge(client, h, a["id"])
    assert r.status_code == 201 and r.json()["status"] == "DEFTER_YUKLENDI"

    url = f"/applications/{a['id']}/demo-belgeler/sicil-fisi"
    assert client.post(url, headers=k).status_code == 403  # fişi öğrenci ekler
    assert "Sicil fişini yükleyin" in client.get("/panel/ogrenci", headers=h).json()["yapilacaklar"][-1]
    r = client.post(url, headers=h)
    assert r.status_code == 201, r.text
    fis = next(d for d in r.json()["documents"] if d["doc_type"] == "SICIL_FISI")
    data = client.get(f"/applications/{a['id']}/documents/{fis['id']}/file", headers=k).content
    with pymupdf.open(stream=data, filetype="pdf") as doc:
        text = doc[0].get_text()
    for beklenen in ("Demo Öğrenci", "202313709001", "Örnek Yazılım Teknolojileri A.Ş.", "02.08.2027"):
        assert beklenen in text
    client.post(f"/applications/{a['id']}/defter/accept", headers=k)
    assert client.post(f"/applications/{a['id']}/complete", headers=k).json()["status"] == "TAMAMLANDI"
    assert client.post(url, headers=h).status_code == 409


def test_only_demo_student(client):
    h = register(client)
    a = create_app(client, h)
    assert demo_belge(client, h, a["id"]).status_code == 403
    assert client.post(f"/applications/{a['id']}/demo-belgeler/sicil-fisi", headers=h).status_code == 403
    assert "telefon" not in client.get(f"/applications/{a['id']}/form", headers=h).json()["veri"]


def test_reset_deletes_only_demo_data(client, h):
    client.put("/settings", json={"buro_eposta": "buro@test.com"}, headers=login(client, "komisyon@test.com"))
    k = login(client, "komisyon@test.com")
    diger_h = register(client)
    diger = create_app(client, diger_h)
    a = create_app(client, h, ucretli=True, password="demo1234")
    assert demo_belge(client, h, a["id"]).status_code == 201
    client.post(f"/applications/{a['id']}/audit/ai", headers=k)
    client.post(f"/applications/{a['id']}/decision", json={"karar": "onay"}, headers=k)
    assert client.post("/batches", json={"application_ids": [a["id"]]}, headers=k).status_code == 201
    demo_belge(client, h, a["id"])
    client.post(f"/applications/{a['id']}/demo-belgeler/sicil-fisi", headers=h)
    client.post(f"/applications/{a['id']}/defter/accept", headers=k)
    assert client.post(f"/applications/{a['id']}/complete", headers=k).json()["status"] == "TAMAMLANDI"
    with Session(engine) as s:
        dosyalar = [Path(d.stored_path) for d in s.exec(select(Document))]
    assert dosyalar and all(p.exists() for p in dosyalar)

    assert client.post("/demo/sifirla", headers=diger_h).status_code == 403
    assert client.post("/demo/sifirla", headers=k).status_code == 403
    assert client.post("/demo/sifirla", headers=h).status_code == 204
    assert client.get("/panel/ogrenci", headers=h).json()["basvuru"] is None  # oturum açık kalır
    with Session(engine) as s:
        assert [x.id for x in s.exec(select(Application))] == [diger["id"]]
        for tablo in (Document, AuditRun, Batch, Transfer):
            assert s.exec(select(tablo)).first() is None
        assert {x.application_id for x in s.exec(select(StatusHistory))} <= {diger["id"]}
        assert {x.application_id for x in s.exec(select(Notification))} <= {diger["id"], None}
    assert not any(p.exists() for p in dosyalar)
    assert client.post("/demo/sifirla", headers=h).status_code == 204  # boşken de çalışır
    yeni = create_app(client, h, password="demo1234")
    assert demo_belge(client, h, yeni["id"]).status_code == 201
