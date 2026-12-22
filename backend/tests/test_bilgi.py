"""Herkese açık staj sayfası: bilgi, belge indirme, girişsiz chatbot."""


def test_bilgi_public(client):
    r = client.get("/bilgi")
    assert r.status_code == 200
    b = r.json()
    assert "40 iş günü" in b["yonerge"] and b["sss"][0]["soru"] == "Staj kaç iş günü olmalı?"
    assert "Yaz stajı dönemleri" in b["takvim"]
    dosyalar = {x["dosya"] for x in b["belgeler"]}
    assert {"staj_yonergesi.pdf", "ek1_yaz_staji_kabul_formu.docx", "staj_sicil_fisi.docx"} <= dosyalar


def test_belge_download_and_traversal(client):
    r = client.get("/bilgi/belge/staj_yonergesi.pdf")
    assert r.status_code == 200 and r.content[:4] == b"%PDF"
    assert client.get("/bilgi/belge/README.md").status_code == 404
    assert client.get("/bilgi/belge/..%2Fchat%2Fsss.md").status_code == 404


def test_public_chat_stores_nothing(client):
    r = client.post("/chat/genel", json={"soru": "Staj kaç iş günü olmalı?"}).json()
    assert r["tur"] == "cevap" and "20 iş günü" in r["yanit"]
    r = client.post("/chat/genel", json={"soru": "Yurt dışında yapılan staj kabul ediliyor mu?"}).json()
    assert r["tur"] == "bilinmiyor" and "Giriş yaparsanız" in r["yanit"] and r["soru_id"] is None
    assert client.post("/chat/genel", json={"soru": "  "}).status_code == 422
