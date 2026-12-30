"""Staj chatbot'u (Adım 8): yönerge + geçmiş S-C + takvim, prompt'a düz metin olarak (vektör DB yok).

- `ClaudeChatBot`: tarih sorularında `is_gunu_say` aracını çağırır (kural motorundaki iş günü fonksiyonu).
- `FakeChatBot`: anahtar kelime eşleşmesi (testler, API yok).
Yanıt türü: cevap | konu_disi | bilinmiyor. "bilinmiyor" komisyona düşer (router).
"""

from __future__ import annotations

import json
import os
import re
from datetime import date
from pathlib import Path
from typing import Literal, Protocol

from ..audit.calendar import AYLAR, current_windows, gun_ay, upcoming_holidays
from ..audit.workdays import count_workdays
from .extractor import MODEL, ExtractionError
from .schema import Strict

DATA_DIR = Path(__file__).resolve().parents[2] / "data" / "chat"


class ChatCevap(Strict):
    tur: Literal["cevap", "konu_disi", "bilinmiyor"]
    yanit: str


class ChatBot(Protocol):
    name: str

    def answer(self, soru: str, extra_sss: list[tuple[str, str]]) -> ChatCevap: ...


def donem_text() -> str:
    lines = ["Yaz stajı dönemleri (staj bütünleme bitişinden sonra başlar, güz başlangıcından önce biter):"]
    for w in current_windows(date.today()):
        end = f"{gun_ay(w.latest_end)} {w.latest_end.year}" if w.latest_end else "takvim henüz yayımlanmadı"
        start = f"{gun_ay(w.earliest_start)} {w.earliest_start.year}"
        lines.append(f"- {w.egitim_yili}: en erken başlama {start}, en geç bitiş {end}")
    return "\n".join(lines)


def calendar_text() -> str:
    """Chatbot için: staj dönemleri + ileriye dönük tatiller."""
    lines = [donem_text(), "Resmî, millî ve dinî tatiller:"]
    for h in upcoming_holidays(date.today()):
        notes = [n for n, on in (("yarım gün", h.yarim_gun), ("tahminî, Diyanet takvimi bekleniyor", not h.kesin)) if on]
        lines.append(f"- {gun_ay(h.baslangic, h.bitis)} {h.bitis.year}: {h.ad}" + (f" ({', '.join(notes)})" if notes else ""))
    return "\n".join(lines)


def parse_sss(text: str) -> list[tuple[str, str]]:
    return re.findall(r"^S:\s*(.+?)\nC:\s*(.+?)$", text, flags=re.M)


def knowledge(extra_sss: list[tuple[str, str]]) -> tuple[str, list[tuple[str, str]]]:
    """(prompt metni, tüm S-C listesi). extra_sss: komisyonun onaylayıp eklediği yanıtlar."""
    from ..kaynak import kaynak

    yonerge = kaynak("yonerge")
    sss = parse_sss(kaynak("sss")) + parse_sss(kaynak("soru_cevap")) + extra_sss
    sss_text = "\n\n".join(f"S: {s}\nC: {c}" for s, c in sss)
    return f"{yonerge}\n\n# Geçmiş soru-cevaplar\n\n{sss_text}\n\n# Akademik takvim\n\n{calendar_text()}", sss


def workdays_tool(baslangic: str, bitis: str, cumartesi: bool) -> str:
    try:
        a, b = date.fromisoformat(baslangic), date.fromisoformat(bitis)
    except ValueError:
        return "Hata: tarihler YYYY-AA-GG biçiminde olmalı."
    n = count_workdays(a, b, saturday=cumartesi)
    return f"{baslangic} – {bitis} arası (iki gün dahil{', cumartesiler dahil' if cumartesi else ''}): {n:g} iş günü."


def _fold(text: str) -> str:
    """Türkçe harfleri sadeleştirir: "İŞ GÜNÜ" ve "is gunu" aynı eşleşir."""
    return text.replace("İ", "i").lower().translate(str.maketrans("çğıöşü", "cgiosu"))


_AY_NO = {_fold(ad): i for i, ad in enumerate(AYLAR, start=1)}
_TARIH_RE = re.compile(rf"\b(\d{{1,2}})(?:[./](\d{{1,2}})[./]|\s+({'|'.join(_AY_NO)})\s+)(\d{{4}})\b")

# Kısa aralık: "15-21 Temmuz 2027", "15 Temmuz - 6 Ağustos 2027", "15-21.07.2027" (ilk tarihin ay/yılı ikinciden)
_ARALIK_RE = re.compile(rf"\b(\d{{1,2}})(?:\s+({'|'.join(_AY_NO)})|[./](\d{{1,2}}))?\s*(?:[-–—]|\bile\b|\bve\b)\s*"
                        rf"(\d{{1,2}})(?:\s+({'|'.join(_AY_NO)})\s+|[./](\d{{1,2}})[./])(\d{{4}})\b")


def _uzun_aralik(m: re.Match) -> str:
    g1, ad1, ay1, g2, ad2, ay2, yil = m.groups()
    son = ay2 or _AY_NO[ad2]
    return f"{g1}.{ay1 or _AY_NO.get(ad1) or son}.{yil} {g2}.{son}.{yil}"


def workdays_answer(soru: str) -> str | None:
    """Soru tam iki tarih arasındaki iş gününü soruyorsa kural motorunun yanıtı; değilse None (modele sorulur)."""
    text = _ARALIK_RE.sub(_uzun_aralik, _fold(soru))
    if not re.search(r"\bis\s*gun", text):
        return None
    try:
        dates = [date(int(y), int(m) if m else _AY_NO[ad], int(d)) for d, m, ad, y in _TARIH_RE.findall(text)]
    except ValueError:  # ör. 31.02.2027
        return None
    if len(dates) != 2 or not 0 <= (dates[1] - dates[0]).days <= 366:
        return None
    a, b = dates
    out = f"{a:%d.%m.%Y} – {b:%d.%m.%Y} arasında (iki gün dahil) {count_workdays(a, b):g} iş günü var."
    if "cumartesi" in text:
        out += f" Firma cumartesi de çalışıyorsa {count_workdays(a, b, saturday=True):g} iş günü."
    return out + " Resmî tatiller düşüldü."


TOOLS = [{
    "name": "is_gunu_say",
    "description": ("İki tarih arasındaki iş günü sayısını resmî takvime göre hesaplar (iki uç dahil; bayramlar "
                    "düşülür, arifeler ve 28 Ekim yarım gün). Staj süresi / iş günü sorularında kendin sayma, bunu çağır."),
    "strict": True,
    "input_schema": {
        "type": "object",
        "properties": {
            "baslangic": {"type": "string", "format": "date"},
            "bitis": {"type": "string", "format": "date"},
            "cumartesi": {"type": "boolean", "description": "Firma cumartesi çalışıyorsa true."},
        },
        "required": ["baslangic", "bitis", "cumartesi"],
        "additionalProperties": False,
    },
}]

SYSTEM_PROMPT = """\
Bir üniversitenin zorunlu staj sürecinde öğrencilerin sorularını yanıtlayan asistansın. Türkçe, kısa yanıt ver.
Yalnız aşağıdaki BİLGİ bölümüne ve is_gunu_say aracının sonucuna dayan.

Yanıt türü (tur):
- cevap: Soru staj süreciyle ilgili ve yanıt BİLGİ'de ya da araç sonucunda var.
- konu_disi: Soru staj süreciyle ilgisiz (ör. hava durumu, ödev, genel sohbet). yanit: kısa bir ret cümlesi.
- bilinmiyor: Soru stajla ilgili ama yanıt BİLGİ'de yok ya da emin değilsin. Tahmin etme; soru komisyona iletilecek.
  yanit: komisyona ne sorulduğunu bir cümleyle özetle.
Tarih ya da iş günü hesabı gerekiyorsa is_gunu_say aracını çağır; kendin sayma. Çıkan sayıyı yanıtta mutlaka yaz.

# BİLGİ

"""

OUTPUT_SCHEMA = {
    "type": "object",
    "properties": {
        "tur": {"type": "string", "enum": ["cevap", "konu_disi", "bilinmiyor"]},
        "yanit": {"type": "string"},
    },
    "required": ["tur", "yanit"],
    "additionalProperties": False,
}

MAX_TOOL_ROUNDS = 4


class ClaudeChatBot:
    name = "claude"

    def __init__(self, model: str = MODEL, effort: str = os.getenv("STAJ_CHAT_EFFORT", "low")):
        self.model = model
        self.effort = effort  # sohbet: düşük efor yeterli, hızlı yanıt

    def answer(self, soru: str, extra_sss: list[tuple[str, str]]) -> ChatCevap:
        import anthropic as a

        client = a.Anthropic()  # kimlik bilgisi ortamdan: ANTHROPIC_API_KEY ya da `ant auth login`
        system = SYSTEM_PROMPT + knowledge(extra_sss)[0]
        messages: list[dict] = [{"role": "user", "content": soru}]
        try:
            for _ in range(MAX_TOOL_ROUNDS + 1):
                r = client.beta.messages.create(
                    model=self.model,
                    max_tokens=16000,
                    system=system,
                    thinking={"type": "adaptive"},
                    output_config={"effort": self.effort, "format": {"type": "json_schema", "schema": OUTPUT_SCHEMA}},
                    tools=TOOLS,
                    betas=["server-side-fallback-2026-07-01"],
                    fallbacks="default",
                    messages=messages,
                )
                if r.stop_reason == "refusal":
                    raise ExtractionError("Model isteği reddetti.")
                if r.stop_reason == "max_tokens":
                    raise ExtractionError("Model çıktısı yarıda kesildi (max_tokens).")
                if r.stop_reason != "tool_use":
                    break
                messages.append({"role": "assistant", "content": r.content})
                messages.append({"role": "user", "content": [
                    {"type": "tool_result", "tool_use_id": b.id, "content": workdays_tool(**b.input)}
                    if b.name == "is_gunu_say" else
                    {"type": "tool_result", "tool_use_id": b.id, "content": "Bilinmeyen araç.", "is_error": True}
                    for b in r.content if b.type == "tool_use"
                ]})
            else:
                raise ExtractionError("Araç çağrısı sınırı aşıldı.")
        except a.AuthenticationError as e:
            raise ExtractionError("API kimlik bilgisi yok/geçersiz (ANTHROPIC_API_KEY ya da `ant auth login`).") from e
        except a.RateLimitError as e:
            raise ExtractionError("API hız sınırı aşıldı; sonra tekrar deneyin.") from e
        except a.APIStatusError as e:
            raise ExtractionError(f"API hatası ({e.status_code}): {e.message}") from e
        except a.APIConnectionError as e:
            raise ExtractionError("API'ye bağlanılamadı.") from e
        except a.AnthropicError as e:
            raise ExtractionError(f"API istemcisi hatası: {e}") from e

        text = next((b.text for b in r.content if b.type == "text"), None)
        if text is None:
            raise ExtractionError("Modelden metin yanıtı gelmedi.")
        try:
            return ChatCevap.model_validate(json.loads(text))
        except ValueError as e:
            raise ExtractionError(f"Model çıktısı şemaya uymuyor: {e}") from e


# --- sahte sağlayıcı -------------------------------------------------------------------------------------

TOPIC_WORDS = ("staj", "defter", "ek-1", "ek1", "ek-2", "komisyon", "sigorta", "firma", "başvur", "basvur",
               "onay", "iş gün", "is gun", "sicil", "danışman", "takvim", "bayram", "kaşe", "imza", "ücret")
STOP = {"staj", "stajı", "stajın", "nasıl", "nedir", "kadar", "mıyım", "miyim", "olmalı", "gerekir", "ederim",
        "yapar", "kim", "ne", "zaman", "için", "veya", "ile", "bir", "mi", "mı"}
DATE_RE = re.compile(r"(\d{1,2})[./](\d{1,2})[./](\d{4})")


def _words(text: str) -> set[str]:
    return {w for w in re.findall(r"\w+", text.lower().replace("İ", "i")) if len(w) >= 4 and w not in STOP}


class FakeChatBot:
    """Deterministik: iki tarih → iş günü; S-C sorusunun kelimelerinin ≥%60'ı soruda → o yanıt; stajla ilgisiz → konu dışı."""

    name = "fake"

    def answer(self, soru: str, extra_sss: list[tuple[str, str]]) -> ChatCevap:
        low = soru.lower()
        dates = DATE_RE.findall(soru)
        if len(dates) >= 2:
            (d1, m1, y1), (d2, m2, y2) = dates[:2]
            text = workdays_tool(f"{y1}-{int(m1):02}-{int(d1):02}", f"{y2}-{int(m2):02}-{int(d2):02}",
                                 "cumartesi" in low)
            return ChatCevap(tur="cevap", yanit=text)
        q = _words(soru)
        score = lambda sc: len(q & (w := _words(sc[0]))) / (len(w) or 1)  # noqa: E731
        best = max(knowledge(extra_sss)[1], key=score, default=None)
        if best and score(best) >= 0.6:
            return ChatCevap(tur="cevap", yanit=best[1])
        if not any(t in low for t in TOPIC_WORDS):
            return ChatCevap(tur="konu_disi", yanit="Bu konu dışı.")
        return ChatCevap(tur="bilinmiyor", yanit=soru)


def get_chatbot() -> ChatBot:
    provider = os.getenv("STAJ_LLM_PROVIDER", "claude")
    if provider == "fake":
        return FakeChatBot()
    if provider == "gemini":
        from .gemini import GeminiChatBot

        return GeminiChatBot()
    return ClaudeChatBot()
