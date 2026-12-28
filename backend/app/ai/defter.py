"""Staj defteri özeti (Adım 7): taranmış defter PDF'i → genel özet + sayfa sayfa not.

Rapor: ~200 defter × ~20 sayfa satır satır okunamıyor. YZ özet çıkarır ve komisyonun bakması
gereken sayfaları işaretler; kabul/ret kararı komisyonundur.
- `ClaudeDefterSummarizer`: PDF'i belge bloğu olarak gönderir (taranmış sayfalar da okunur).
- `FakeDefterSummarizer`: PDF'in metin katmanından basit özet (testler, sahte defterler; API yok).
"""

from __future__ import annotations

import base64
import os
import re
from typing import Protocol

import pymupdf

from .extractor import MODEL, ExtractionError
from .schema import Strict, _inline_refs

EFFORT = os.getenv("STAJ_DEFTER_EFFORT", "low")  # özet yol göstericidir, kararı komisyon verir: hız öncelikli


class SayfaNotu(Strict):
    sayfa: int  # 1'den başlar
    ozet: str
    dikkat: str | None  # komisyonun bakması gereken durum; yoksa null


class DefterOzeti(Strict):
    genel_ozet: str
    sayfalar: list[SayfaNotu]


def json_schema() -> dict:
    schema = DefterOzeti.model_json_schema()
    return _inline_refs(schema, schema.get("$defs", {}))


class DefterSummarizer(Protocol):
    name: str

    def summarize(self, pdf: bytes) -> DefterOzeti: ...


def page_count(pdf: bytes) -> int:
    with pymupdf.open(stream=pdf, filetype="pdf") as doc:
        return doc.page_count


SYSTEM_PROMPT = """\
Bir üniversitenin staj komisyonu için öğrencilerin taranmış staj defterlerini özetliyorsun.
Komisyon yüzlerce defteri satır satır okuyamıyor; senin özetine bakıp şüpheli sayfaları açacak.

- genel_ozet: Öğrenci firmada hangi işleri yaptı, hangi teknolojileri kullandı; 3-5 cümle, Türkçe.
- sayfalar: Her sayfa için bir kayıt (sayfa 1'den başlar). ozet: o sayfada anlatılan iş, 1-2 cümle.
- dikkat: Komisyonun bakması gereken bir durum varsa kısaca yaz, yoksa null. Örnekler:
  sayfa boş ya da okunamıyor; tarih, imza ya da kaşe eksik; başka bir sayfanın tekrarı;
  staj konusuyla ilgisiz içerik; internetten kopyalanmış gibi genel metin.
- Kabul/ret kararı verme; yalnız gözlemini yaz. Okuyamadığın yeri tahmin etme, "okunamıyor" de.
"""


class ClaudeDefterSummarizer:
    name = "claude"

    def __init__(self, model: str = MODEL, effort: str = EFFORT):
        self.model = model
        self.effort = effort

    def summarize(self, pdf: bytes) -> DefterOzeti:
        import anthropic as a

        client = a.Anthropic()  # kimlik bilgisi ortamdan: ANTHROPIC_API_KEY ya da `ant auth login`
        n = page_count(pdf)
        content = [
            {"type": "document", "source": {"type": "base64", "media_type": "application/pdf",
                                            "data": base64.standard_b64encode(pdf).decode("ascii")}},
            {"type": "text", "text": f"Bu {n} sayfalık staj defterini şemaya göre özetle."},
        ]
        try:
            with client.beta.messages.stream(
                model=self.model,
                max_tokens=32000,
                system=SYSTEM_PROMPT,
                thinking={"type": "adaptive"},
                output_config={"effort": self.effort, "format": {"type": "json_schema", "schema": json_schema()}},
                betas=["server-side-fallback-2026-07-01"],
                fallbacks="default",
                messages=[{"role": "user", "content": content}],
            ) as stream:
                response = stream.get_final_message()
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

        if response.stop_reason == "refusal":
            raise ExtractionError("Model isteği reddetti.")
        if response.stop_reason == "max_tokens":
            raise ExtractionError("Model çıktısı yarıda kesildi (max_tokens).")
        text = next((b.text for b in response.content if b.type == "text"), None)
        if text is None:
            raise ExtractionError("Modelden metin yanıtı gelmedi.")
        try:
            return DefterOzeti.model_validate_json(text)
        except ValueError as e:
            raise ExtractionError(f"Model çıktısı şemaya uymuyor: {e}") from e


MIN_TEXT = 40  # bundan az yazılı sayfa "boş/okunamıyor" sayılır


class FakeDefterSummarizer:
    """Metin katmanından deterministik özet: sayfanın ilk cümleleri + boş/tekrar sayfa uyarısı."""

    name = "fake"

    def summarize(self, pdf: bytes) -> DefterOzeti:
        try:
            doc = pymupdf.open(stream=pdf, filetype="pdf")
        except Exception as e:  # noqa: BLE001
            raise ExtractionError(f"Defter PDF'i açılamadı: {type(e).__name__}") from e
        notes: list[SayfaNotu] = []
        seen: dict[str, int] = {}
        with doc:
            for i, page in enumerate(doc, start=1):
                text = re.sub(r"\s+", " ", page.get_text()).strip()
                dikkat = None
                if len(text) < MIN_TEXT:
                    dikkat = "Sayfada neredeyse hiç yazı yok (boş ya da okunamayan tarama olabilir)."
                elif text in seen:
                    dikkat = f"{seen[text]}. sayfanın tekrarı."
                else:
                    seen[text] = i
                ozet = text[:200] + ("…" if len(text) > 200 else "") if text else "(metin yok)"
                notes.append(SayfaNotu(sayfa=i, ozet=ozet, dikkat=dikkat))
        flagged = sum(1 for n in notes if n.dikkat)
        return DefterOzeti(
            genel_ozet=(f"{len(notes)} sayfalık defter (sahte özet: her sayfanın ilk cümleleri). "
                        + (f"{flagged} sayfada dikkat notu var." if flagged else "Dikkat notu yok.")),
            sayfalar=notes,
        )


def get_summarizer() -> DefterSummarizer:
    provider = os.getenv("STAJ_LLM_PROVIDER", "claude")
    if provider == "fake":
        return FakeDefterSummarizer()
    if provider == "gemini":
        from .gemini import GeminiDefterSummarizer

        return GeminiDefterSummarizer()
    return ClaudeDefterSummarizer()


def replace_pages(original: bytes, pages: list[int], replacement: bytes) -> bytes:
    """`pages` (1'den başlar, artan) sırayla `replacement`ın sayfalarıyla değiştirilir."""
    with pymupdf.open(stream=original, filetype="pdf") as old, \
            pymupdf.open(stream=replacement, filetype="pdf") as rep, pymupdf.open() as out:
        if rep.page_count != len(pages):
            raise ValueError(f"{len(pages)} sayfa bekleniyordu, yüklenen dosyada {rep.page_count} sayfa var.")
        k = 0
        for i in range(old.page_count):
            if i + 1 in pages:
                out.insert_pdf(rep, from_page=k, to_page=k)
                k += 1
            else:
                out.insert_pdf(old, from_page=i, to_page=i)
        return out.tobytes(garbage=3, deflate=True)
