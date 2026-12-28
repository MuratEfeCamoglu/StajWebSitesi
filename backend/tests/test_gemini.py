"""Gemini sağlayıcısı: gerçek API çağrısı yok, HTTP yanıtı taklit edilir."""

import io
import json
import urllib.error

import pytest

from app.ai import gemini, get_extractor
from app.ai.chat import get_chatbot
from app.ai.defter import get_summarizer
from app.ai.extractor import ExtractionError
from app.ai.pdf import render_pages

from .test_vercel import EK1

EXTRACTION = json.loads(EK1.with_suffix(".extraction.json").read_text(encoding="utf-8"))["extraction"]


def output(data, status="completed"):
    return {"status": status, "steps": [{"type": "thought", "signature": "x"}, {
        "type": "model_output", "content": [{"type": "text", "text": json.dumps(data, ensure_ascii=False)}]}]}


@pytest.fixture()
def api(client, monkeypatch):  # client: tablolar (chatbot bilgi kaynağını veritabanından okur)
    """Sıradaki yanıtı döndürür; istek gövdelerini `sent` içinde toplar."""
    monkeypatch.setenv("STAJ_LLM_PROVIDER", "gemini")
    monkeypatch.setenv("GEMINI_API_KEY", " gizli-anahtar\n")
    monkeypatch.setattr(gemini, "RETRY_WAITS", (0, 0))

    class Api:
        replies: list = []
        sent: list = []
        timeouts: list = []

    fake = Api()
    fake.replies, fake.sent, fake.timeouts = [], [], []

    def urlopen(req, timeout):
        assert req.get_header("X-goog-api-key") == "gizli-anahtar" and "gizli" not in req.full_url
        fake.sent.append(json.loads(req.data))
        fake.timeouts.append(timeout)
        r = fake.replies.pop(0)
        if isinstance(r, int):
            raise urllib.error.HTTPError(req.full_url, r, "hata", {}, io.BytesIO(b'{"error": {"message": "ayrinti"}}'))
        return io.BytesIO(json.dumps(r).encode())

    monkeypatch.setattr(gemini.urllib.request, "urlopen", urlopen)
    return fake


def test_extract_converts_boxes_to_pixels(api):
    data = json.loads(json.dumps(EXTRACTION))
    data["imza_kase_kutusu"] = {"sayfa": 1, "x0": 0, "y0": 500, "x1": 1000, "y1": 1000}
    data["ogrenci_onay_kutusu"] = {"sayfa": 9, "x0": 0, "y0": 0, "x1": 1, "y1": 1}  # olmayan sayfa
    api.replies = [output(data)]
    pages = render_pages(EK1.read_bytes())
    r = get_extractor().extract(pages, "")
    k = r.imza_kase_kutusu
    assert (k.x0, k.y0, k.x1, k.y1) == (0, round(pages[0].height / 2), pages[0].width, pages[0].height)
    assert r.ogrenci_onay_kutusu is None
    body = api.sent[0]
    assert body["store"] is False and body["input"][0]["content"][1]["mime_type"] == "image/png"
    assert "0-1000" in body["system_instruction"]


def test_summarize_sends_pdf(api):
    api.replies = [output({"genel_ozet": "Özet", "sayfalar": [{"sayfa": 1, "ozet": "a", "dikkat": None}]})]
    assert get_summarizer().summarize(EK1.read_bytes()).genel_ozet == "Özet"
    assert api.sent[0]["input"][0]["content"][0]["mime_type"] == "application/pdf"


def test_chat_tool_loop(api):
    call = {"type": "function_call", "id": "c1", "name": "is_gunu_say",
            "arguments": {"baslangic": "2027-07-15", "bitis": "2027-07-21", "cumartesi": False}}
    first = {"status": "requires_action", "steps": [{"type": "thought", "signature": "imza"}, call]}
    api.replies = [first, output({"tur": "cevap", "yanit": "4 iş günü."})]
    assert get_chatbot().answer("Temmuz 2027'nin 15'inden 21'ine kaç iş günü?", []).yanit == "4 iş günü."
    _, thought, sent_call, result = api.sent[1]["input"]
    assert thought["signature"] == "imza" and sent_call == call
    assert {b["model"] for b in api.sent} == {gemini.CHAT_MODEL} and set(api.timeouts) == {gemini.CHAT_TIMEOUT}
    assert result["call_id"] == "c1" and "4 iş günü" in result["result"][0]["text"]


@pytest.mark.parametrize(("replies", "match"), [
    ([403], "geçersiz"), ([429], "kotası"), ([400], "ayrinti"), ([503, 503, 503], "503"),
    ([output({}, "incomplete")], "yarıda"), ([output({}, "failed")], "failed"),
    ([output({"tur": "x"})], "şemaya uymuyor"), ([{"status": "completed", "steps": []}], "metin yanıtı"),
])
def test_errors(api, replies, match):
    api.replies = list(replies)
    with pytest.raises(ExtractionError, match=match):
        get_chatbot().answer("Staj kaç gün?", [])
    assert not api.replies


def test_retries_transient_error(api):
    api.replies = [503, output({"tur": "cevap", "yanit": "Tamam."})]
    assert get_chatbot().answer("Staj kaç gün?", []).yanit == "Tamam."


def test_missing_key(api, monkeypatch):
    monkeypatch.delenv("GEMINI_API_KEY")
    with pytest.raises(ExtractionError, match="GEMINI_API_KEY"):
        get_chatbot().answer("Staj kaç gün?", [])


@pytest.mark.parametrize(("soru", "beklenen"), [
    ("15.07.2027 ile 21.07.2027 arası kaç iş günü?", "4 iş günü"),
    ("15 TEMMUZ 2027 - 21 Temmuz 2027 kaç İŞ GÜNÜ", "4 iş günü"),
    ("15-21 Temmuz 2027 kaç iş günü?", "4 iş günü"),
    ("15 ile 21 Temmuz 2027 arası kaç iş günü?", "4 iş günü"),
    ("15–21.07.2027 kaç iş günü?", "4 iş günü"),
    ("2 Ağustos - 27 Ağustos 2027 kaç iş günü?", "20 iş günü"),
    ("15/07/2027 21/07/2027 kac is gunu, cumartesi calisiyoruz", "5 iş günü"),
])
def test_two_dates_are_counted_without_model(api, soru, beklenen):
    c = get_chatbot().answer(soru, [])
    assert c.tur == "cevap" and beklenen in c.yanit and not api.sent


@pytest.mark.parametrize("soru", [
    "Stajım 02.08.2027 ile 27.08.2027 arası, defteri ne zaman teslim ederim?",  # iş günü sorusu değil
    "31 Aralık - 5 Ocak 2028 kaç iş günü?",
    "31.02.2027 ile 05.03.2027 arası kaç iş günü?", "21.07.2027 ile 15.07.2027 arası kaç iş günü?",
    "01.01.0001 ile 01.01.9999 arası kaç iş günü?", "15.07.2027'den sonra 20 iş günü ne zaman biter?",
])
def test_other_questions_go_to_model(api, soru):
    api.replies = [output({"tur": "cevap", "yanit": "model"})]
    assert get_chatbot().answer(soru, []).yanit == "model"
