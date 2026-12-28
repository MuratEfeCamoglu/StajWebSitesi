"""Google Gemini sağlayıcısı (STAJ_LLM_PROVIDER=gemini): EK-1 okuma, defter özeti, chatbot.

Interactions API'ye düz HTTP isteği; anahtar GEMINI_API_KEY (Google AI Studio). İstemler ve şemalar Claude ile ortaktır.
Ücretsiz kotada Google gönderilen içeriği ürünlerini geliştirmek için kullanabilir: yalnız sahte veri.
"""

from __future__ import annotations

import base64
import json
import os
import time
import urllib.error
import urllib.request

from . import chat, defter, extractor
from .extractor import EFFORT, ExtractionError
from .pdf import PageImage
from .schema import EK1Extraction, Kutu
from .schema import json_schema as ek1_schema

API_URL = "https://generativelanguage.googleapis.com/v1beta/interactions"
MODEL = os.getenv("STAJ_LLM_MODEL", "gemini-helium")
TIMEOUT = 300  # saniye
# Sohbette öğrenci ekranda bekler: hızlı model. Yanıt gecikirse tarayıcı bağlantısı kopmadan soru komisyona düşer.
CHAT_MODEL = os.getenv("STAJ_CHAT_MODEL", "gemini-3.5-flash-lite")
CHAT_TIMEOUT = 40
RETRY_WAITS = (2, 5)  # geçici sunucu hatalarında (5xx) bekleme, saniye

# Gemini konumları piksel değil, 0-1000 arası oranla verir; _to_pixels() geri çevirir.
BOX_PROMPT = """
KOORDİNATLAR: Yukarıda "mutlak piksel" denen her yerde piksel yerine sayfaya oranla 0-1000 arası tam sayı ver
(x0, x1: sayfa genişliğinin binde kaçı; y0, y1: sayfa yüksekliğinin binde kaçı; sol üst köşe 0,0).
"""


def _post(body: dict, timeout: int) -> dict:
    key = os.getenv("GEMINI_API_KEY", "").strip()
    if not key:
        raise ExtractionError("GEMINI_API_KEY tanımlı değil.")
    req = urllib.request.Request(API_URL, data=json.dumps(body).encode(), method="POST", headers={
        "Content-Type": "application/json", "x-goog-api-key": key, "Api-Revision": "2026-05-20",
    })
    for wait in (*RETRY_WAITS, None):
        try:
            with urllib.request.urlopen(req, timeout=timeout) as r:
                return json.load(r)
        except urllib.error.HTTPError as e:
            if e.code >= 500 and wait is not None:
                time.sleep(wait)
                continue
            if e.code in (401, 403):
                raise ExtractionError("Gemini anahtarı geçersiz ya da yetkisiz (GEMINI_API_KEY).") from e
            if e.code == 429:
                raise ExtractionError("Gemini kotası doldu; sonra tekrar deneyin.") from e
            raise ExtractionError(f"Gemini API hatası ({e.code}): {_error_message(e)}") from e
        except (OSError, ValueError) as e:  # bağlantı, zaman aşımı, bozuk yanıt
            raise ExtractionError("Gemini API'ye bağlanılamadı.") from e
    raise AssertionError("ulaşılamaz")


def _error_message(e: urllib.error.HTTPError) -> str:
    try:
        return str(json.load(e)["error"]["message"])[:300]
    except (OSError, ValueError, KeyError, TypeError):
        return e.reason


def _ask(system: str, steps: list[dict], schema: dict, effort: str, model: str, tools: list[dict] | None = None,
         timeout: int = TIMEOUT) -> dict:
    body = {
        "model": model,
        "store": False,  # istek Google'da konuşma olarak saklanmasın
        "system_instruction": system,
        "input": steps,
        "generation_config": {"thinking_level": effort},
        "response_format": {"type": "text", "mime_type": "application/json", "schema": schema},
    }
    if tools:
        body["tools"] = tools
    r = _post(body, timeout)
    status = r.get("status")
    if status == "incomplete":
        raise ExtractionError("Model çıktısı yarıda kesildi.")
    if status not in ("completed", "requires_action"):
        raise ExtractionError(f"Model yanıt veremedi ({status}).")
    return r


def _parse(response: dict, model_class):
    outputs = [s for s in response.get("steps", []) if s.get("type") == "model_output"]
    text = "".join(c.get("text", "") for c in outputs[-1].get("content", []) if c.get("type") == "text") if outputs else ""
    if not text:
        raise ExtractionError("Modelden metin yanıtı gelmedi.")
    try:
        return model_class.model_validate_json(text)
    except ValueError as e:
        raise ExtractionError(f"Model çıktısı şemaya uymuyor: {e}") from e


def _user(content: list[dict]) -> dict:
    return {"type": "user_input", "content": content}


def _b64(data: bytes) -> str:
    return base64.standard_b64encode(data).decode("ascii")


def _to_pixels(x: EK1Extraction, pages: list[PageImage]) -> None:
    def convert(k: Kutu | None) -> Kutu | None:
        if k is None or not 1 <= k.sayfa <= len(pages):
            return None
        p = pages[k.sayfa - 1]
        return Kutu(sayfa=k.sayfa, x0=round(k.x0 * p.width / 1000), y0=round(k.y0 * p.height / 1000),
                    x1=round(k.x1 * p.width / 1000), y1=round(k.y1 * p.height / 1000))

    x.imza_kase_kutusu = convert(x.imza_kase_kutusu)
    x.ogrenci_onay_kutusu = convert(x.ogrenci_onay_kutusu)
    for mark in (x.yetkili_kase, x.yetkili_imza, x.ogrenci_imza):
        mark.konum = convert(mark.konum)


class GeminiExtractor:
    name = "gemini"

    def __init__(self, model: str = MODEL, effort: str = EFFORT):
        self.model = model
        self.effort = effort

    def extract(self, pages: list[PageImage], pdf_sha256: str) -> EK1Extraction:
        content: list[dict] = []
        for i, p in enumerate(pages, start=1):
            content.append({"type": "text", "text": f"Sayfa {i}:"})
            content.append({"type": "image", "data": _b64(p.png), "mime_type": "image/png"})
        content.append({"type": "text", "text": "Bu EK-1 formunu oku ve şemaya göre doldur."})
        r = _ask(extractor.SYSTEM_PROMPT + BOX_PROMPT, [_user(content)], ek1_schema(), self.effort, self.model)
        result = _parse(r, EK1Extraction)
        _to_pixels(result, pages)
        return result


class GeminiDefterSummarizer:
    name = "gemini"

    def __init__(self, model: str = MODEL, effort: str = defter.EFFORT):
        self.model = model
        self.effort = effort

    def summarize(self, pdf: bytes) -> defter.DefterOzeti:
        content = [
            {"type": "document", "data": _b64(pdf), "mime_type": "application/pdf"},
            {"type": "text", "text": f"Bu {defter.page_count(pdf)} sayfalık staj defterini şemaya göre özetle."},
        ]
        r = _ask(defter.SYSTEM_PROMPT, [_user(content)], defter.json_schema(), self.effort, self.model)
        return _parse(r, defter.DefterOzeti)


CHAT_TOOLS = [{"type": "function", "name": t["name"], "description": t["description"], "parameters": t["input_schema"]}
              for t in chat.TOOLS]


def _run_tool(call: dict) -> dict:
    if call.get("name") != "is_gunu_say":
        text = "Bilinmeyen araç."
    else:
        try:
            text = chat.workdays_tool(**call.get("arguments") or {})
        except TypeError:
            text = "Hata: baslangic, bitis ve cumartesi verilmeli."
    return {"type": "function_result", "name": call.get("name"), "call_id": call.get("id"),
            "result": [{"type": "text", "text": text}]}


class GeminiChatBot:
    name = "gemini"

    def __init__(self, model: str = CHAT_MODEL, effort: str = os.getenv("STAJ_CHAT_EFFORT", "low")):
        self.model = model
        self.effort = effort

    def answer(self, soru: str, extra_sss: list[tuple[str, str]]) -> chat.ChatCevap:
        if hesap := chat.workdays_answer(soru):  # hızlı model sayıyı bazen atlıyor: kesin hesap koddan
            return chat.ChatCevap(tur="cevap", yanit=hesap)
        system = chat.SYSTEM_PROMPT + chat.knowledge(extra_sss)[0]
        steps = [_user([{"type": "text", "text": soru}])]
        for _ in range(chat.MAX_TOOL_ROUNDS + 1):
            r = _ask(system, steps, chat.OUTPUT_SCHEMA, self.effort, self.model, CHAT_TOOLS, CHAT_TIMEOUT)
            calls = [s for s in r.get("steps", []) if s.get("type") == "function_call"]
            if not calls:
                return _parse(r, chat.ChatCevap)
            # store=False: model adımları (düşünme dahil) olduğu gibi geri gönderilmeli.
            steps += r["steps"] + [_run_tool(c) for c in calls]
        raise ExtractionError("Araç çağrısı sınırı aşıldı.")
