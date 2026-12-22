"""Gereksinim dokümanına göre eklenen akışlar: kimlik doğrulama, panolar, arama, bildirim merkezi,
defter kabulü, toplu aktarım, ayarlar."""

from tests.conftest import login, register
from tests.test_api import TC, create_app, kimlik, upload
from tests.test_defter import SICIL, TEMIZ, pdf_file, school_approved

KOM = {"email": "komisyon@test.com"}


def form(client, h, **kw):
    body = {"donem": "2025-26", "ucretli": False, "firma_adi": "Örnek A.Ş.", "baslama_tarihi": "2026-07-06",
            "bitis_tarihi": "2026-07-31", **kw}
    return client.post("/applications", json=body, headers=h)


# --- §3.3 kimlik doğrulama -----------------------------------------------------------

def test_identity_check_gates_application_form(client):
    h = register(client)
    assert form(client, h, dogrulama="uydurma").status_code == 403
    r = client.post("/auth/kimlik-dogrula", json={"password": "yanlis", "tc_kimlik_no": TC}, headers=h)
    assert r.status_code == 403 and "parola" in r.json()["detail"]
    r = client.post("/auth/kimlik-dogrula", json={"password": "parola123", "tc_kimlik_no": "12345678901"}, headers=h)
    assert r.status_code == 403 and "TC" in r.json()["detail"]

    tok = kimlik(client, h)
    r = form(client, h, dogrulama=tok)
    assert r.status_code == 201, r.text
    assert (r.json()["firma_adi"], r.json()["baslama_tarihi"]) == ("Örnek A.Ş.", "2026-07-06")
    assert form(client, h, dogrulama=tok).status_code == 403  # tek kullanımlık

    # ilk doğrulamada TC hesaba bağlandı; başka TC kabul edilmez
    r = client.post("/auth/kimlik-dogrula", json={"password": "parola123", "tc_kimlik_no": "10000000078"}, headers=h)
    assert r.status_code == 403 and "eşleşmiyor" in r.json()["detail"]
    # tarih kontrolü
    assert form(client, h, dogrulama=kimlik(client, h), bitis_tarihi="2026-07-01").status_code == 422


def test_identity_check_only_for_students(client):
    hk = login(client, **KOM)
    r = client.post("/auth/kimlik-dogrula", json={"password": "demo1234", "tc_kimlik_no": TC}, headers=hk)
    assert r.status_code == 403


def test_identity_token_belongs_to_student(client):
    h1 = register(client)
    h2 = register(client, email="ikinci@test.com", ogrenci_no="202313709046")
    assert form(client, h2, dogrulama=kimlik(client, h1)).status_code == 403


# --- §3.2 / §3.5 panolar + arama --------------------------------------------------------

def test_student_panel(client):
    h = register(client)
    p = client.get("/panel/ogrenci", headers=h).json()
    assert p["basvuru"] is None and "Staj Başvurusu Yap" in p["yapilacaklar"][0]
    a = create_app(client, h)
    upload(client, h, a["id"])
    p = client.get("/panel/ogrenci", headers=h).json()
    assert p["basvuru"]["id"] == a["id"] and p["basvuru_sayisi"] == 1
    assert p["okunmamis"] == 1 and p["son_bildirimler"][0]["event"] == "BASVURU_GONDERILDI"
    assert p["sicil_fisi_alindi"] is False
    ad = {t["ad"]: t["tarih"] for t in p["onemli_tarihler"]}
    assert ad["Staj başlangıcı"] == "2026-07-06" and ad["2025-26 yaz stajı en erken başlama"] == "2026-07-15"
    assert client.get("/panel/komisyon", headers=h).status_code == 403


def test_commission_panel_and_search(client):
    h = register(client)
    hk = login(client, **KOM)
    a = create_app(client, h)
    upload(client, h, a["id"])
    client.post("/chat", json={"soru": "Staj sırasında yurt dışına çıkabilir miyim?"}, headers=h)
    p = client.get("/panel/komisyon", headers=hk).json()
    assert p["toplam"] == 1 and p["durumlar"]["YUKLENDI"] == 1 and p["bekleyen_inceleme"] == 1
    assert p["chat_bekleyen"] + p["chat_inceleme"] >= 1

    assert [x["id"] for x in client.get("/applications?q=ayşe", headers=hk).json()] == [a["id"]]
    assert [x["id"] for x in client.get("/applications?q=örnek yazılım", headers=hk).json()] == [a["id"]]
    assert client.get("/applications?q=202313709999", headers=hk).json() == []


# --- §3.13 bildirim merkezi -------------------------------------------------------------

def test_notification_center_unread_and_mark_read(client):
    h = register(client)
    a = create_app(client, h)
    upload(client, h, a["id"])
    client.post("/notifications/test", headers=h)
    assert client.get("/notifications/okunmamis", headers=h).json() == {"sayi": 2}
    first = client.get("/notifications", headers=h).json()[0]
    assert first["read_at"] is None
    assert client.post("/notifications/okundu", json={"ids": [first["id"]]}, headers=h).json() == {"sayi": 1}
    assert client.post("/notifications/okundu", json={}, headers=h).json() == {"sayi": 0}
    assert all(n["read_at"] for n in client.get("/notifications", headers=h).json())


# --- §3.8 defter kabul + §3.10 toplu aktarım ------------------------------------------------

def test_batch_transfer(client):
    h = register(client)
    hk = login(client, **KOM)
    a = school_approved(client, h, hk)
    b = create_app(client, h)
    client.post(f"/applications/{a['id']}/defter", files=pdf_file(TEMIZ), headers=h)
    client.post(f"/applications/{a['id']}/defter/accept", headers=hk)
    client.post(f"/applications/{a['id']}/sicil-fisi", files=pdf_file(SICIL), headers=hk)
    assert client.get("/panel/komisyon", headers=hk).json()["tamamlanmaya_hazir"] == 1
    assert client.post("/transfers/batch", json={"application_ids": [a["id"]]}, headers=h).status_code == 403
    r = client.post("/transfers/batch", json={"application_ids": [a["id"], b["id"], 999]}, headers=hk).json()
    assert r["tamamlanan"] == [a["id"]]
    assert {e["application_id"] for e in r["hatali"]} == {b["id"], 999}
    assert client.get(f"/applications/{a['id']}", headers=hk).json()["status"] == "TAMAMLANDI"
    assert client.get("/panel/ogrenci", headers=h).json()["basvuru"]["id"] == b["id"]


# --- §3.12 geçmiş soru-cevap araması ---------------------------------------------------------

def test_chat_question_search(client):
    h = register(client)
    hk = login(client, **KOM)
    client.post("/chat", json={"soru": "Staj sırasında yurt dışına çıkabilir miyim?"}, headers=h)
    all_q = (client.get("/chat/sorular?durum=acik", headers=hk).json()
             + client.get("/chat/sorular?durum=inceleme", headers=hk).json())
    assert any("yurt dışı" in q["soru"] for q in all_q)
    for durum in ("acik", "inceleme"):
        hits = client.get(f"/chat/sorular?durum={durum}&q=YURT DIŞI", headers=hk).json()
        assert all("yurt dışı" in (q["soru"] + (q["yanit"] or "")).casefold() for q in hits)
        assert client.get(f"/chat/sorular?durum={durum}&q=zzzz", headers=hk).json() == []


# --- §3.14 ayarlar ------------------------------------------------------------------------------

def test_settings_chat_sources(client):
    h = register(client)
    hk = login(client, **KOM)
    assert client.get("/ayarlar/kaynaklar", headers=h).status_code == 403
    ks = {k["ad"]: k for k in client.get("/ayarlar/kaynaklar", headers=hk).json()}
    assert set(ks) == {"yonerge", "sss"} and not ks["sss"]["ozel"]
    assert client.put("/ayarlar/kaynaklar/sss", json={"metin": "biçimsiz"}, headers=hk).status_code == 422
    sss = ks["sss"]["metin"] + "\nS: Kantin indirimi var mı?\nC: Stajyerlere kantin indirimi yoktur.\n"
    r = client.put("/ayarlar/kaynaklar/sss", json={"metin": sss}, headers=hk)
    assert r.status_code == 200 and r.json()["ozel"]
    assert any(s["soru"] == "Kantin indirimi var mı?" for s in client.get("/bilgi").json()["sss"])
    client.put("/ayarlar/kaynaklar/sss", json={"metin": None}, headers=hk)
    assert not any(s["soru"] == "Kantin indirimi var mı?" for s in client.get("/bilgi").json()["sss"])


def test_settings_calendar_override(client):
    hk = login(client, **KOM)
    ds = {d["egitim_yili"]: d for d in client.get("/ayarlar/donemler", headers=hk).json()}
    assert ds["2026-27"]["guz_baslangic"] is None and not ds["2026-27"]["ozel"]
    bad = {"egitim_yili": "2026-28", "butunleme_bitis": "2027-07-02"}
    assert client.put("/ayarlar/donemler", json=bad, headers=hk).status_code == 422
    body = {"egitim_yili": "2026-27", "butunleme_bitis": "2027-07-02", "guz_baslangic": "2027-09-20"}
    ds = {d["egitim_yili"]: d for d in client.put("/ayarlar/donemler", json=body, headers=hk).json()}
    assert ds["2026-27"]["ozel"] and ds["2026-27"]["en_gec_bitis"] == "2027-09-19"
    assert "en geç bitiş 19 Eylül 2027" in client.get("/bilgi").json()["takvim"]
    ds = {d["egitim_yili"]: d for d in client.delete("/ayarlar/donemler/2026-27", headers=hk).json()}
    assert ds["2026-27"]["guz_baslangic"] is None and not ds["2026-27"]["ozel"]


def test_settings_users(client):
    hk = login(client, **KOM)
    body = {"email": "Yeni.Danisman@test.com", "ad_soyad": "Yeni Danışman", "role": "danisman",
            "password": "parola123"}
    r = client.post("/ayarlar/kullanicilar", json=body, headers=hk)
    assert r.status_code == 201 and r.json()["email"] == "yeni.danisman@test.com"
    assert client.post("/ayarlar/kullanicilar", json=body, headers=hk).status_code == 409
    hd = login(client, "yeni.danisman@test.com", "parola123")
    assert client.get("/transfers", headers=hd).status_code == 200
    uid = r.json()["id"]
    assert client.put(f"/ayarlar/kullanicilar/{uid}", json={"role": "komisyon"}, headers=hk).json()["role"] == "komisyon"
    me = client.get("/auth/me", headers=hk).json()["id"]
    assert client.put(f"/ayarlar/kullanicilar/{me}", json={"role": "danisman"}, headers=hk).status_code == 409
    emails = [u["email"] for u in client.get("/ayarlar/kullanicilar", headers=hk).json()]
    assert emails == ["komisyon@test.com", "yeni.danisman@test.com"]
