"""Adım 8: chatbot — bilinen / konu dışı / bilinmeyen soru, iş günü aracı, komisyon yanıtı + bildirim."""

import json
from types import SimpleNamespace as NS

from app.ai import chat as chatmod
from tests.conftest import login, register

KOM = {"email": "komisyon@test.com"}


def ask(client, h, soru):
    r = client.post("/chat", json={"soru": soru}, headers=h)
    assert r.status_code == 200, r.text
    return r.json()


def test_demo_three_questions(client):
    h = register(client)
    known = ask(client, h, "Staj kaç iş günü olmalı?")
    assert known["tur"] == "cevap" and "20 iş günü" in known["yanit"] and known["soru_id"] is None

    off = ask(client, h, "Yarın hava yağmurlu olacak mı?")
    assert off["tur"] == "konu_disi" and "konu dışı" in off["yanit"]

    unknown = ask(client, h, "Yurt dışında yapılan staj kabul ediliyor mu?")
    assert unknown["tur"] == "bilinmiyor" and unknown["soru_id"]
    mine = client.get("/chat/sorularim", headers=h).json()  # konu dışı kaydedilmez; bot yanıtı kaydedilir
    assert [(q["soru"], q["bot"]) for q in mine] == [("Yurt dışında yapılan staj kabul ediliyor mu?", False),
                                                     ("Staj kaç iş günü olmalı?", True)]
    assert mine[0]["yanit"] is None and "20 iş günü" in mine[1]["yanit"]


def test_department_qa_answers_but_not_listed(client):
    h = register(client)
    r = ask(client, h, "Erasmus stajı zorunlu staj yerine geçer mi?")
    assert r["tur"] == "cevap" and "komisyon" in r["yanit"]
    assert not any("Erasmus" in s["soru"] for s in client.get("/bilgi").json()["sss"])  # yalnız chatbot kaynağı


def test_workday_question_uses_rule_engine(client):
    h = register(client)
    # 2027-07-15 (bayram) dahil: 15–21 Temmuz 2027 → Per(tatil) Cum Pzt Sal Çar = 4 iş günü
    r = ask(client, h, "15.07.2027 ile 21.07.2027 arası stajım kaç iş günü?")
    assert r["tur"] == "cevap" and "4 iş günü" in r["yanit"]


def test_commission_answers_and_student_notified(client):
    h = register(client)
    qid = ask(client, h, "Yurt dışında yapılan staj kabul ediliyor mu?")["soru_id"]
    hk = login(client, **KOM)

    acik = client.get("/chat/sorular", headers=hk).json()
    assert [q["id"] for q in acik] == [qid] and acik[0]["ogrenci"]["ad_soyad"] == "Ayşe Yılmaz"
    kn = client.get("/notifications", headers=hk).json()
    assert kn[0]["event"] == "CHAT_SORU" and "Yurt dışında" in kn[0]["body"] and "Ayşe Yılmaz" in kn[0]["body"]

    r = client.post(f"/chat/sorular/{qid}/yanit", json={"yanit": "Evet, EK-1 aynı şekilde doldurulur.",
                                                         "sss_ekle": True}, headers=hk)
    assert r.status_code == 200 and r.json()["sss"] is True
    assert client.get("/chat/sorular", headers=hk).json() == []
    assert [q["id"] for q in client.get("/chat/sorular?durum=yanitlanan", headers=hk).json()] == [qid]

    notes = client.get("/notifications", headers=h).json()
    assert notes[0]["event"] == "CHAT_YANIT" and notes[0]["subject"] == "Sorunuz yanıtlandı"
    assert "EK-1 aynı şekilde" in notes[0]["body"] and notes[0]["delivery"] == "dosya"

    # Onaylanan yanıt bilgi kaynağına girdi: aynı soru artık bot tarafından yanıtlanır.
    again = ask(client, h, "Yurt dışında staj kabul ediliyor mu?")
    assert again["tur"] == "cevap" and "EK-1 aynı şekilde" in again["yanit"]

    # Düzeltme: yeniden bildirilir.
    client.post(f"/chat/sorular/{qid}/yanit", json={"yanit": "Düzeltme: bölüm onayı gerekir."}, headers=hk)
    assert client.get("/notifications", headers=h).json()[0]["subject"] == "Sorunuzun yanıtı düzeltildi"


def test_commission_reviews_bot_answers(client):
    h = register(client)
    hk = login(client, **KOM)
    ask(client, h, "Staj kaç iş günü olmalı?")
    ask(client, h, "EK-1 formunu kim imzalar?")
    assert client.get("/chat/sorular", headers=hk).json() == []  # bot yanıtları "yanıt bekleyen"de değil
    assert client.get("/notifications", headers=hk).json() == []  # bot yanıtlayınca komisyona bildirim yok

    inc = client.get("/chat/sorular?durum=inceleme", headers=hk).json()
    assert [q["soru"] for q in inc] == ["EK-1 formunu kim imzalar?", "Staj kaç iş günü olmalı?"]
    assert all(q["bot"] and q["yanit"] for q in inc)
    ek1, gun = inc[0]["id"], inc[1]["id"]

    # Doğru → onay + "yanıt doğrudur" bildirimi
    r = client.post(f"/chat/sorular/{gun}/onayla", headers=hk)
    assert r.status_code == 200 and r.json()["onaylandi_at"]
    n = client.get("/notifications", headers=h).json()[0]
    assert n["event"] == "CHAT_ONAY" and n["subject"] == "Size verilen yanıt doğrudur" and "20 iş günü" in n["body"]
    assert client.post(f"/chat/sorular/{gun}/onayla", headers=hk).status_code == 409

    # Yanlış → düzelt + bilgi kaynağına ekle; öğrenciye düzeltme bildirimi
    r = client.post(f"/chat/sorular/{ek1}/yanit", json={"yanit": "Düzeltme: işyeri yetkilisi ıslak imza atar.",
                                                       "sss_ekle": True}, headers=hk)
    assert r.status_code == 200 and r.json()["sss"] is True
    assert client.get("/notifications", headers=h).json()[0]["subject"] == "Sorunuzun yanıtı düzeltildi"

    assert client.get("/chat/sorular?durum=inceleme", headers=hk).json() == []
    assert {q["id"] for q in client.get("/chat/sorular?durum=yanitlanan", headers=hk).json()} == {gun, ek1}
    assert client.get("/chat/sorular?durum=xyz", headers=hk).status_code == 422


def test_roles_and_validation(client):
    h = register(client)
    hk = login(client, **KOM)
    assert client.post("/chat", json={"soru": "staj?"}, headers=hk).status_code == 403
    assert client.get("/chat/sorular", headers=h).status_code == 403
    assert client.post("/chat", json={"soru": "   "}, headers=h).status_code == 422
    assert client.post("/chat/sorular/999/yanit", json={"yanit": "x"}, headers=hk).status_code == 404
    assert client.post("/chat/sorular/999/onayla", headers=hk).status_code == 404
    assert client.post("/chat/sorular/1/onayla", headers=h).status_code == 403


def test_model_error_escalates(client, monkeypatch):
    class Broken:
        def answer(self, *_):
            raise chatmod.ExtractionError("API'ye bağlanılamadı.")

    monkeypatch.setattr("app.routers.chat.get_chatbot", lambda: Broken())
    h = register(client)
    r = ask(client, h, "Staj kaç iş günü olmalı?")
    assert r["tur"] == "bilinmiyor" and r["soru_id"]


def test_claude_bot_tool_loop(monkeypatch):
    """Sahte API istemcisi: önce is_gunu_say çağrısı, sonra JSON yanıt. Araç sonucu modele dönmeli."""
    calls = []

    def create(**kw):
        calls.append(kw)
        if len(calls) == 1:
            return NS(stop_reason="tool_use", content=[NS(type="tool_use", id="t1", name="is_gunu_say",
                                                         input={"baslangic": "2027-07-15", "bitis": "2027-07-21",
                                                                "cumartesi": False})])
        tool_result = kw["messages"][-1]["content"][0]
        assert tool_result["tool_use_id"] == "t1" and "4 iş günü" in tool_result["content"]
        return NS(stop_reason="end_turn",
                  content=[NS(type="text", text=json.dumps({"tur": "cevap", "yanit": "4 iş günü."}))])

    import anthropic

    monkeypatch.setattr(anthropic, "Anthropic", lambda: NS(beta=NS(messages=NS(create=create))))
    c = chatmod.ClaudeChatBot().answer("15-21 Temmuz 2027 kaç iş günü?", [])
    assert c.tur == "cevap" and c.yanit == "4 iş günü." and len(calls) == 2
    assert "Geçmiş soru-cevaplar" in calls[0]["system"] and "2026-27" in calls[0]["system"]
    assert calls[0]["tools"][0]["name"] == "is_gunu_say"


def test_bilgi_public_includes_added_sss(client):
    n = len(client.get("/bilgi").json()["sss"])
    h = register(client)
    q = ask(client, h, "Yurt dışında yapılan staj kabul ediliyor mu?")
    kh = login(client, **KOM)
    client.post(f"/chat/sorular/{q['soru_id']}/yanit", json={"yanit": "Evet, kabul edilir.", "sss_ekle": True}, headers=kh)
    sss = client.get("/bilgi").json()["sss"]
    assert len(sss) == n + 1 and sss[-1]["yanit"] == "Evet, kabul edilir."
