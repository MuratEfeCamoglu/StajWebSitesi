"""Demo öğrenci: dolu form + tek istekle hazır belgeler."""

import pytest
from sqlmodel import Session

from app.auth import hash_password
from app.db import engine
from app.demo import DEMO_OGRENCI, TC
from app.models import Role, User
from tests.conftest import login, register
from tests.test_api import create_app, kimlik
from tests.test_formlar import pdf_text


@pytest.fixture()
def h(client, monkeypatch):
    monkeypatch.setenv("STAJ_AI_AUTO", "1")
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
    assert b["status"] == "ON_DENETIM_UYGUN", b["history"][-1]["note"]
    marks = {r["rule_no"]: r["verdict"] for r in b["son_denetim"]["results"]}
    assert marks[19] == marks[20] == marks[22] == "doğru"

    k = login(client, "komisyon@test.com")
    assert client.post(f"/applications/{a['id']}/audit/ai", headers=k).status_code == 200  # yeniden çalıştırılabilir
    assert client.post(f"/applications/{a['id']}/decision", json={"karar": "onay"}, headers=k).status_code == 200
    assert demo_belge(client, h, a["id"]).status_code == 409
    assert client.post("/batches", json={"application_ids": [a["id"]]}, headers=k).status_code == 201
    r = demo_belge(client, h, a["id"])
    assert r.status_code == 201 and r.json()["status"] == "DEFTER_YUKLENDI"


def test_only_demo_student(client):
    h = register(client)
    a = create_app(client, h)
    assert demo_belge(client, h, a["id"]).status_code == 403
    assert "telefon" not in client.get(f"/applications/{a['id']}/form", headers=h).json()["veri"]
