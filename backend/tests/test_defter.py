"""Adım 7: staj defteri (özet, sayfa reddi, sayfa yeniden yükleme), sicil fişi, final aktarım."""

import io
from pathlib import Path

import pymupdf
import pytest
from openpyxl import load_workbook
from sqlmodel import Session, select

from app.ai.defter import replace_pages
from app.db import engine
from app.models import StatusHistory
from tests.conftest import login, register
from tests.test_api import PDF
from tests.test_office import BURO, approved_app

DATA = Path(__file__).resolve().parent.parent / "data" / "fake_defter"
TEMIZ = (DATA / "defter_temiz.pdf").read_bytes()
SORUNLU = (DATA / "defter_sorunlu.pdf").read_bytes()
DUZELTME = (DATA / "defter_duzeltme.pdf").read_bytes()
SICIL = (DATA / "sicil_fisi.pdf").read_bytes()


def pdf_file(data, name="defter.pdf"):
    return {"file": (name, data, "application/pdf")}


def school_approved(client, h, hk):
    """Başvuruyu okul onayı verilmiş duruma getirir (defter aşamasının başı)."""
    a = approved_app(client, h, hk)
    client.put("/settings", json={"buro_eposta": BURO}, headers=hk)
    client.post("/batches", json={"application_ids": [a["id"]]}, headers=hk)
    r = client.post(f"/applications/{a['id']}/approval-document", files=pdf_file(PDF, "onay.pdf"), headers=hk)
    assert r.json()["status"] == "OKUL_ONAYI_VERILDI"
    return a


def page_texts(data: bytes) -> list[str]:
    with pymupdf.open(stream=data, filetype="pdf") as d:
        return [p.get_text() for p in d]


@pytest.fixture()
def users(client):
    return register(client), login(client, "komisyon@test.com")


def test_defter_only_after_school_approval(client, users):
    h, hk = users
    a = approved_app(client, h, hk)
    r = client.post(f"/applications/{a['id']}/defter", files=pdf_file(TEMIZ), headers=h)
    assert r.status_code == 409
    # genel belge ucundan defter / sicil fişi yüklenemez
    r = client.post(f"/applications/{a['id']}/documents", headers=h, data={"doc_type": "DEFTER"}, files=pdf_file(TEMIZ))
    assert r.status_code == 422


def test_upload_defter_creates_summary(client, users):
    h, hk = users
    a = school_approved(client, h, hk)
    assert client.post(f"/applications/{a['id']}/defter", files=pdf_file(TEMIZ), headers=hk).status_code == 403
    bad = client.post(f"/applications/{a['id']}/defter", files=pdf_file(b"%PDF bozuk"), headers=h)
    assert bad.status_code == 422
    r = client.post(f"/applications/{a['id']}/defter", files=pdf_file(SORUNLU), headers=h)
    assert r.status_code == 201, r.text
    assert r.json()["status"] == "DEFTER_YUKLENDI"
    d = client.get(f"/applications/{a['id']}", headers=hk).json()["defter"]
    assert d["sayfa_sayisi"] == 6 and d["version"] == 1 and d["acik_talep"] is None
    ozet = d["ozet"]
    assert ozet["source"] == "fake" and ozet["error"] is None and len(ozet["sayfalar"]) == 6
    flagged = {p["sayfa"]: p["dikkat"] for p in ozet["sayfalar"] if p["dikkat"]}
    assert set(flagged) == {3, 5} and "tekrarı" in flagged[5]


def test_page_revision_and_reupload_only_those_pages(client, users):
    h, hk = users
    a = school_approved(client, h, hk)
    client.post(f"/applications/{a['id']}/defter", files=pdf_file(SORUNLU), headers=h)
    url = f"/applications/{a['id']}/defter/revision"
    assert client.post(url, json={"sayfalar": [3], "aciklama": "x"}, headers=h).status_code == 403
    assert client.post(url, json={"sayfalar": [9], "aciklama": "x"}, headers=hk).status_code == 422
    assert client.post(url, json={"sayfalar": [3], "aciklama": "  "}, headers=hk).status_code == 422
    r = client.post(url, json={"sayfalar": [5, 3, 3], "aciklama": "3. sayfa boş, 5. sayfa tekrar."}, headers=hk)
    assert r.status_code == 200, r.text
    d = r.json()
    assert d["status"] == "DEFTER_DUZELTME_ISTENDI"
    assert d["defter"]["acik_talep"]["sayfalar"] == [3, 5]
    # final onay açık talep varken yapılamaz
    assert client.post(f"/applications/{a['id']}/complete", headers=hk).status_code == 409

    pages_url = f"/applications/{a['id']}/defter/pages"
    with pymupdf.open(stream=DUZELTME, filetype="pdf") as doc:  # 2 sayfa istenirken tek sayfa
        doc.select([0])
        wrong = doc.tobytes()
    r = client.post(pages_url, files=pdf_file(wrong), headers=h)
    assert r.status_code == 422 and "2 sayfa bekleniyordu" in r.json()["detail"]

    r = client.post(pages_url, files=pdf_file(DUZELTME), headers=h)
    assert r.status_code == 201, r.text
    d = r.json()
    assert d["status"] == "DEFTER_YUKLENDI"
    assert d["defter"]["version"] == 2 and d["defter"]["sayfa_sayisi"] == 6 and d["defter"]["acik_talep"] is None
    assert d["defter"]["talepler"][0]["resolved_document_id"] == d["defter"]["document_id"]
    texts = page_texts(client.get(f"/applications/{a['id']}/documents/{d['defter']['document_id']}/file",
                                  headers=h).content)
    assert "3. gün" in texts[2] and "5. gün" in texts[4] and "1. gün" in texts[0]
    # yeni sürümün özetinde dikkat notu kalmadı
    ozet = client.get(f"/applications/{a['id']}", headers=hk).json()["defter"]["ozet"]
    assert not any(p["dikkat"] for p in ozet["sayfalar"])
    # talep yokken sayfa yüklenemez
    assert client.post(pages_url, files=pdf_file(DUZELTME), headers=h).status_code == 409


def test_student_uploads_sicil_fisi(client, users):
    h, hk = users
    a = school_approved(client, h, hk)
    url = f"/applications/{a['id']}/sicil-fisi"
    assert client.post(url, files=pdf_file(SICIL, "sicil.pdf"), headers=hk).status_code == 403
    r = client.post(url, files=pdf_file(SICIL, "sicil.pdf"), headers=h)
    assert r.status_code == 201, r.text
    doc = next(x for x in r.json()["documents"] if x["doc_type"] == "SICIL_FISI")
    assert r.json()["status"] == "OKUL_ONAYI_VERILDI"  # durum değişmez, geçmişe not düşer
    assert "Sicil fişi" in r.json()["history"][-1]["note"]
    for who in (h, hk):
        assert client.get(f"/applications/{a['id']}/documents/{doc['id']}/file", headers=who).content == SICIL


def test_old_commission_scans_stay_hidden_from_student(client, users):
    """Komisyonun eskiden mühürlü zarftan taradığı fiş öğrenciye açılmaz."""
    h, hk = users
    a = school_approved(client, h, hk)
    d = client.post(f"/applications/{a['id']}/sicil-fisi", files=pdf_file(SICIL), headers=h).json()
    doc = next(x for x in d["documents"] if x["doc_type"] == "SICIL_FISI")
    with Session(engine) as s:
        row = s.exec(select(StatusHistory).where(StatusHistory.note == "Sicil fişi yüklendi (sürüm 1).")).one()
        row.note = "Sicil fişi arşive eklendi (sürüm 1)."
        s.add(row)
        s.commit()
    view = client.get(f"/applications/{a['id']}", headers=h).json()
    assert all(x["doc_type"] != "SICIL_FISI" for x in view["documents"])
    file = f"/applications/{a['id']}/documents/{doc['id']}/file"
    assert client.get(file, headers=h).status_code == 404
    assert client.get(file, headers=hk).content == SICIL


def test_complete_transfers_to_advisor_list(client, users):
    h, hk = users
    hd = register_advisor(client)
    a = school_approved(client, h, hk)
    done = f"/applications/{a['id']}/complete"
    assert client.post(done, headers=hk).status_code == 409  # defter yok
    client.post(f"/applications/{a['id']}/defter", files=pdf_file(TEMIZ), headers=h)
    r = client.post(done, headers=hk)
    assert r.status_code == 409 and "kabul" in r.json()["detail"]
    assert client.post(f"/applications/{a['id']}/defter/accept", headers=h).status_code == 403
    r = client.post(f"/applications/{a['id']}/defter/accept", headers=hk)
    assert r.status_code == 200 and r.json()["status"] == "DEFTER_KABUL_EDILDI"
    # kabulden sonra öğrenci defteri değiştiremez
    assert client.post(f"/applications/{a['id']}/defter", files=pdf_file(TEMIZ), headers=h).status_code == 409
    r = client.post(done, headers=hk)
    assert r.status_code == 409 and "sicil" in r.json()["detail"]
    client.post(f"/applications/{a['id']}/sicil-fisi", files=pdf_file(SICIL), headers=h)
    assert client.post(done, headers=h).status_code == 403
    r = client.post(done, headers=hk)
    assert r.status_code == 200, r.text
    assert r.json()["status"] == "TAMAMLANDI"
    assert client.post(done, headers=hk).status_code == 409
    # tamamlandıktan sonra defter değiştirilemez
    assert client.post(f"/applications/{a['id']}/defter", files=pdf_file(TEMIZ), headers=h).status_code == 409

    assert client.get("/transfers", headers=h).status_code == 403
    rows = client.get("/transfers", headers=hd).json()
    assert len(rows) == 1
    t = rows[0]
    assert (t["ogrenci_no"], t["ad_soyad"], t["donem"]) == ("202313709045", "Ayşe Yılmaz", "2026-27")
    assert t["firma"] and t["baslama"] and t["bitis"]
    assert client.get("/transfers?donem=2024-25", headers=hd).json() == []
    # danışman başvuru ayrıntısına erişemez, yalnız listeyi görür
    assert client.get(f"/applications/{a['id']}", headers=hd).status_code == 403

    x = client.get("/transfers.xlsx", headers=hd)
    assert x.status_code == 200
    ws = load_workbook(io.BytesIO(x.content)).active
    assert ws["B1"].value == "Öğrenci No" and ws["B2"].value == "202313709045" and ws["E2"].value == t["firma"]


def test_defter_and_completion_notifications(client, users):
    h, hk = users
    a = school_approved(client, h, hk)
    client.post(f"/applications/{a['id']}/defter", files=pdf_file(SORUNLU), headers=h)
    client.post(f"/applications/{a['id']}/defter/revision", json={"sayfalar": [3, 5], "aciklama": "Boş ve tekrar."},
                headers=hk)
    client.post(f"/applications/{a['id']}/defter/pages", files=pdf_file(DUZELTME), headers=h)
    client.post(f"/applications/{a['id']}/sicil-fisi", files=pdf_file(SICIL), headers=h)
    client.post(f"/applications/{a['id']}/defter/accept", headers=hk)
    client.post(f"/applications/{a['id']}/complete", headers=hk)
    notes = client.get("/notifications", headers=h).json()
    events = [n["event"] for n in notes]
    assert "DEFTER_YUKLENDI" not in events  # öğrencinin kendi yüklemesi bildirilmez
    rev = next(n for n in notes if n["event"] == "DEFTER_DUZELTME_ISTENDI")
    assert "3, 5. sayfaları kabul edilmedi" in rev["body"] and "Komisyon notu: Boş ve tekrar." in rev["body"]
    assert any(n["event"] == "DEFTER_KABUL_EDILDI" for n in notes)
    end = next(n for n in notes if n["event"] == "TAMAMLANDI")
    assert ("staj süreciniz staj komisyonu tarafından tamamlanmıştır, danışmanınızın not girişi beklenmektedir"
            in end["body"])


def test_summary_rerun_and_error_recorded(client, users, monkeypatch):
    h, hk = users
    a = school_approved(client, h, hk)
    client.post(f"/applications/{a['id']}/defter", files=pdf_file(TEMIZ), headers=h)

    from app.ai import ExtractionError
    from app.ai.defter import get_summarizer
    from app.main import app

    class Broken:
        name = "claude"

        def summarize(self, pdf):
            raise ExtractionError("API'ye bağlanılamadı.")

    app.dependency_overrides[get_summarizer] = lambda: Broken()
    try:
        r = client.post(f"/applications/{a['id']}/defter/summary", headers=hk)
    finally:
        app.dependency_overrides.pop(get_summarizer)
    assert r.status_code == 200, r.text
    assert r.json()["ozet"]["error"] == "API'ye bağlanılamadı." and r.json()["ozet"]["sayfalar"] == []
    assert client.post(f"/applications/{a['id']}/defter/summary", headers=h).status_code == 403
    r = client.post(f"/applications/{a['id']}/defter/summary", headers=hk)
    assert r.json()["ozet"]["error"] is None and len(r.json()["ozet"]["sayfalar"]) == 6


def test_accept_does_not_wait_for_summary(client, users, monkeypatch):
    """Komisyon YZ özeti hiç çıkmamışken de defteri elle onaylar."""
    h, hk = users
    a = school_approved(client, h, hk)
    monkeypatch.setattr("app.routers.defter.summarize_in_background", lambda *_: None)
    client.post(f"/applications/{a['id']}/defter", files=pdf_file(TEMIZ), headers=h)
    assert client.get(f"/applications/{a['id']}", headers=hk).json()["defter"]["ozet"] is None
    r = client.post(f"/applications/{a['id']}/defter/accept", headers=hk)
    assert r.status_code == 200 and r.json()["status"] == "DEFTER_KABUL_EDILDI"


def test_replace_pages_keeps_order():
    merged = replace_pages(SORUNLU, [3, 5], DUZELTME)
    texts = page_texts(merged)
    assert len(texts) == 6
    assert [("gün" in t) for t in texts] == [True] * 6
    assert "4. gün" in texts[3] and "5. gün" in texts[4]
    with pytest.raises(ValueError):
        replace_pages(SORUNLU, [3], DUZELTME)


def register_advisor(client):
    from sqlmodel import Session

    from app.auth import hash_password
    from app.db import engine
    from app.models import Role, User

    with Session(engine) as s:
        s.add(User(email="danisman@test.com", password_hash=hash_password("demo1234"), ad_soyad="Danışman",
                   role=Role.DANISMAN))
        s.commit()
    return login(client, "danisman@test.com")
