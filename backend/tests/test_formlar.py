"""Sitede doldurulan formlar (EK-1, EK-2, EK-3) ve tatil takvimi."""

import io
from datetime import date

import openpyxl
import pymupdf
import pytest

from app.audit.calendar import current_windows, gun_ay, holiday_weight, upcoming_holidays
from app.audit.workdays import count_workdays
from app.formlar import iban_gecerli
from tests.conftest import login, register
from tests.test_api import TC, create_app

FORM = {
    "tc_kimlik_no": TC, "dogum_tarihi": "2004-05-09", "telefon": "0532 123 45 67",
    "firma_adi": "Şahin Çağrı Yazılım A.Ş.", "faaliyet_alani": "Yazılım geliştirme", "firma_telefon": "0216 234 34 10",
    "firma_eposta": "info@ornekyazilim.com", "calisan_sayisi": 50, "muhendis_sayisi": 10, "muhendis_alani": "Bilgisayar",
    "baslama_tarihi": "2027-08-02", "bitis_tarihi": "2027-08-27", "staj_turu": "Yazılım stajı",
    "yetkili_ad_soyad": "Deniz Örnek", "yetkili_unvan": "Genel Müdür", "yetkili_eposta": "deniz@ornekyazilim.com",
    "yetkili_telefon": "0216 234 34 10", "onay_tarihi": "2027-07-01",
}
UCRET = {"vergi_no": "1234567890", "sgk_no": "26201 1234567 010", "vergi_dairesi": "Karesi", "firma_adresi": "=Örnek Mah. 1. Sk. No:2 Karesi/Balıkesir",
         "banka": "Örnek Bank / Karesi", "iban": "TR33 0006 1005 1978 6457 8413 26", "ucret": 12500.5}


@pytest.fixture(autouse=True)
def demo_today(monkeypatch):
    monkeypatch.setenv("STAJ_DEMO_TODAY", "2027-07-01")


def put(client, h, app_id, **kw):
    return client.put(f"/applications/{app_id}/form", json={**FORM, **kw}, headers=h)


def pdf_text(client, h, app_id, tur, tc=TC):
    r = client.post(f"/applications/{app_id}/form/{tur}", json={"tc_kimlik_no": tc}, headers=h)
    assert r.status_code == 200, r.text
    doc = pymupdf.open(stream=r.content, filetype="pdf")
    assert len(doc) == 1 and not list(doc[0].widgets())
    assert not any(ord(c) == 0xFFFD for c in doc[0].get_text())
    return " ".join(doc[0].get_text().split())


def test_unpaid_flow(client):
    h = register(client)
    a = create_app(client, h)
    before = client.get(f"/applications/{a['id']}/form", headers=h).json()
    assert before["kayitli"] is False and before["veri"]["firma_adi"] == "Örnek Yazılım A.Ş."
    assert client.post(f"/applications/{a['id']}/form/EK1", json={"tc_kimlik_no": TC}, headers=h).status_code == 409

    r = put(client, h, a["id"])
    assert r.status_code == 200, r.text
    assert r.json()["uyarilar"] == []
    b = r.json()["basvuru"]
    assert b["documents"] == [] and b["status"] == "TASLAK"
    assert b["firma_adi"] == FORM["firma_adi"] and b["baslama_tarihi"] == "2027-08-02"

    saved = client.get(f"/applications/{a['id']}/form", headers=h).json()
    assert saved["kayitli"] and TC not in str(saved)  # TC saklanmaz
    text = pdf_text(client, h, a["id"], "EK1")
    for s in (f"{TC} / T.C.", "Ayşe Yılmaz", "202313709045", "Şahin Çağrı Yazılım A.Ş.", "02.08.2027", "27.08.2027",
              "10 Bilgisayar", "Yazılım stajı / 20 gün", "Deniz Örnek", "01.07.2027", "KDYS.FR.0296", "08.07.2026",
              "Yaz stajı"):
        assert s in text, s
    assert client.post(f"/applications/{a['id']}/form/EK2", json={"tc_kimlik_no": TC}, headers=h).status_code == 422
    assert client.post(f"/applications/{a['id']}/form/EK1", json={"tc_kimlik_no": "12345678901"}, headers=h).status_code == 422


def test_paid_flow_attaches_excel_once(client):
    h = register(client)
    a = create_app(client, h, ucretli=True)
    r = put(client, h, a["id"])
    assert r.status_code == 422 and "IBAN" in r.json()["detail"]

    b = put(client, h, a["id"], **UCRET).json()["basvuru"]
    assert b["eksik_belgeler"] == ["EK1", "EK2"]
    b = put(client, h, a["id"], **UCRET).json()["basvuru"]
    assert [d["version"] for d in b["documents"]] == [1]  # değişiklik yoksa yeni sürüm yok
    doc_id = b["documents"][0]["id"]
    data = client.get(f"/applications/{a['id']}/documents/{doc_id}/file", headers=h).content
    ws = openpyxl.load_workbook(io.BytesIO(data)).active
    assert (ws["B3"].value, ws["C3"].value, ws["U3"].value) == ("Ayşe Yılmaz", TC, "TR330006100519786457841326")
    assert ws["O3"].data_type == "s"  # "=" ile başlayan adres formül değil
    assert ws["H3"].value == "Değil"

    text = pdf_text(client, h, a["id"], "EK2")
    for s in ("12.500,50", "TR33 0006 1005 1978 6457 8413 26", "Bilgisayar Mühendisliği", "1234567890", "26201 1234567 010",
              "Karesi", "02.08.2027 - 27.08.2027", "08.07.2026"):
        assert s in text, s
    assert "202…" not in text  # noktalı tarih yerleri silindi


def test_validation_and_warnings(client):
    h = register(client)
    a = create_app(client, h)
    assert put(client, h, a["id"], tc_kimlik_no="12345678901").status_code == 422
    r = put(client, h, a["id"], telefon="123", yetkili_ad_soyad="Deniz")
    assert r.status_code == 422 and "telefon" in r.json()["detail"].lower() and "Yetkili" in r.json()["detail"]
    r = put(client, h, a["id"], bitis_tarihi="2027-08-20")
    assert r.status_code == 200 and "15 iş günü" in r.json()["uyarilar"][0]


def test_access(client):
    h1 = register(client)
    a = create_app(client, h1)
    h2 = register(client, email="ikinci@test.com", ogrenci_no="202313709046")
    assert put(client, h2, a["id"]).status_code == 404
    assert client.get(f"/applications/{a['id']}/form", headers=login(client, "komisyon@test.com")).status_code == 403


def test_locked_after_approval(client):
    from tests.test_api import upload
    h = register(client)
    a = create_app(client, h)
    upload(client, h, a["id"])
    r = client.post(f"/applications/{a['id']}/decision", json={"karar": "onay"}, headers=login(client, "komisyon@test.com"))
    assert r.status_code == 200, r.text
    assert put(client, h, a["id"]).status_code == 409


def test_iban():
    assert iban_gecerli("TR330006100519786457841326")
    assert not iban_gecerli("TR330006100519786457841327") and not iban_gecerli("DE330006100519786457841326")


# --- Tatiller ---------------------------------------------------------------------

def test_only_current_periods(client):
    """Geçmiş yılların dönemi ve takvimi gösterilmez."""
    b = client.get("/bilgi").json()
    assert "2026-27" in b["takvim"] and "2025-26" not in b["takvim"]
    assert not [d for d in b["belgeler"] if "2025_2026" in d["dosya"]]
    assert current_windows(date(2028, 1, 1)) == []


def test_holiday_weights():
    assert holiday_weight(date(2027, 3, 8)) == 0.5   # Ramazan arifesi
    assert holiday_weight(date(2027, 3, 9)) == holiday_weight(date(2027, 5, 19)) == 1.0
    assert holiday_weight(date(2029, 4, 23)) == 1.0  # arife + 23 Nisan: tam gün
    assert count_workdays(date(2027, 3, 8), date(2027, 3, 12)) == 1.5


def test_upcoming_holidays_and_format(client):
    hs = upcoming_holidays(date(2026, 12, 22))
    assert (hs[0].ad, gun_ay(hs[0].baslangic)) == ("Yılbaşı", "1 Ocak")
    assert all(h.bitis >= date(2026, 12, 22) for h in hs) and {h.baslangic.year for h in hs} == {2027}
    assert gun_ay(date(2027, 3, 9), date(2027, 3, 11)) == "9–11 Mart"
    assert gun_ay(date(2027, 3, 30), date(2027, 4, 1)) == "30 Mart – 1 Nisan"
    assert {h.baslangic.year for h in upcoming_holidays(date(2027, 6, 1))} == {2027, 2028}  # hep bir yıl ileri
    t = client.get("/bilgi").json()["tatiller"]
    assert t and set(t[0]) == {"yil", "tarih", "ad", "tur", "yarim_gun", "kesin"}
