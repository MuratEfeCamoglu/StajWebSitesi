"""VLM ağ geçidi: sayfa görüntüleri → `EK1Extraction`.

Üç sağlayıcı:
- `ClaudeExtractor`: Anthropic API (ANTHROPIC_API_KEY ya da `ant auth login`).
- `GeminiExtractor` (gemini.py): Google Gemini API (GEMINI_API_KEY).
- `FakeExtractor`: önceden hazırlanmış JSON döndürür (testler, sahte veri seti).
`STAJ_LLM_PROVIDER` = "claude" | "gemini" | "fake" ile seçilir.
"""

from __future__ import annotations

import base64
import json
import os
from pathlib import Path
from typing import Protocol

from .pdf import PageImage
from .schema import EK1Extraction, json_schema

MODEL = os.getenv("STAJ_LLM_MODEL", "claude-opus-5-5")
EFFORT = os.getenv("STAJ_LLM_EFFORT", "high")


class ExtractionError(RuntimeError):
    pass


class Extractor(Protocol):
    name: str

    def extract(self, pages: list[PageImage], pdf_sha256: str) -> EK1Extraction: ...


SYSTEM_PROMPT = """\
Bir üniversitenin staj komisyonu için EK-1 "Zorunlu Staj Kabul Formu (Yaz stajı)" belgelerini okuyorsun.
Görevin formdaki değerleri olduğu gibi okumak ve aşağıda tanımlı maddelerde karar vermek.
Kararların komisyon üyelerininkiyle karşılaştırılacak; emin olmadığın yerde "belirsiz" de, tahmin etme.

ALANLAR (alanlar nesnesi)
- Her alana kâğıtta yazan metni düzeltmeden, olduğu gibi yaz. Boş ya da okunamıyorsa null.
- Elle, bilgisayarla ya da o alana basılmış kaşeyle yazılmış olabilir; hepsi geçerli okumadır.
- firma_kase_metni: "Staj yapılan yerin" bölümüne basılmış kaşedeki metnin tamamı; kaşe yoksa null.
- yetkili_kase_metni: işveren/yetkili "İmza/Kaşe" kutusundaki kaşenin metni; kaşe yoksa null.
- staj_gun_sayisi: "Yapacağı Staj Türü ve Gün Sayısı" alanındaki değer.
- ogrenci_onay_tarihi: "Öğrencinin Onayı" kutusundaki tarih.

MODELLE KARAR MADDELERİ
- Madde 0 (belge türü): Sağ üst köşede "EK-1" ve başlıkta "ZORUNLU STAJ KABUL FORMU (Yaz stajı)" yazıyorsa doğru.
  "EK-1A" ya da "Dönem İçi" ibaresi varsa ya da iki ibare çelişiyorsa yanlış.
- Madde 9 (çalışan sayısı): Alan dolu, sıfırdan büyük bir sayıya karşılık geliyor (rakam ya da yazıyla, ör. "elli") → doğru.
- Madde 10 (mühendis sayısı ve alanları): Sıfırdan büyük sayı VE mühendislik alanı (bilgisayar, elektrik, makine vb.) yazılmışsa doğru.
  Yalnızca sayı ("18") yanlıştır.
- Madde 25 (başlık kutusu): Başlık kutusundaki beş değeri baslik_kutusu nesnesine olduğu gibi yaz. Geçerli iki sürüm:
  ilk sürüm  = Doküman No KDYS.FR.0296, İlk Yayın 19.03.2025, Revizyon Tarihi boş, Revizyon No 00, Sayfa No 1/1;
  güncel sürüm = Doküman No KDYS.FR.0296, İlk Yayın 19.03.2025, Revizyon Tarihi 08.07.2026, Revizyon No 01, Sayfa No 1/1.
  Değerler iki sürümden birine tam uyuyorsa doğru; karışmışsa ya da biri farklıysa (elle eklenmiş tarih dahil) yanlış.

İMZA VE KAŞE (yetkili_kase = madde 19, yetkili_imza = madde 20, ogrenci_imza = madde 22)
- var: işaret ilgili kutuda mı? (Yetkili kaşesi ve imzası işveren "İmza/Kaşe" kutusunda; firma kaşesi de isim kaşesi de geçerli.
  Öğrenci imzası "Öğrencinin Onayı" kutusunda.)
- islak: Islak = kâğıda mürekkeple basılmış/atılmış: koyuluk ve çizgi kalınlığı yer yer değişir, kenarlar hafif dağınık,
  kalemin bastırıldığı yerler belirgin, altındaki matbu yazı ve çizgilerle üst üste biner.
- resim_gibi_yapistirilmis: çevresinde düz renkli dikdörtgen zemin, keskin kenarlar, belgenin geri kalanından farklı çözünürlük varsa "evet".
- Fotoğraf/tarama kalitesi karar vermeye yetmiyorsa "belirsiz".
- konum: işaretin kendisini (yalnız imzayı ya da yalnız kaşeyi) saran dikdörtgen, mutlak piksel; işaret yoksa null.

KUTULAR
- imza_kase_kutusu ve ogrenci_onay_kutusu: kutuların sayfa görüntüsündeki yerini mutlak piksel koordinatıyla ver
  (sol üst köşe 0,0; x sağa, y aşağı; sayfa 1'den başlar). Kutu yoksa null.

Gerekçeleri Türkçe ve kısa yaz; okuduğun değeri gerekçede an.
"""


class ClaudeExtractor:
    name = "claude"

    def __init__(self, model: str = MODEL, effort: str = EFFORT):
        self.model = model
        self.effort = effort
        self._client = None

    @property
    def client(self):
        if self._client is None:
            import anthropic

            # Kimlik bilgisi ortamdan: ANTHROPIC_API_KEY ya da `ant auth login` profili.
            self._client = anthropic.Anthropic()
        return self._client

    def extract(self, pages: list[PageImage], pdf_sha256: str) -> EK1Extraction:
        content: list[dict] = []
        for i, p in enumerate(pages, start=1):
            content.append({"type": "text", "text": f"Sayfa {i} ({p.width}x{p.height} piksel):"})
            content.append({"type": "image", "source": {
                "type": "base64", "media_type": "image/png",
                "data": base64.standard_b64encode(p.png).decode("ascii"),
            }})
        content.append({"type": "text", "text": "Bu EK-1 formunu oku ve şemaya göre doldur."})

        import anthropic as a

        try:
            response = self.client.beta.messages.create(
                model=self.model,
                max_tokens=16000,
                system=SYSTEM_PROMPT,
                thinking={"type": "adaptive"},
                output_config={"effort": self.effort, "format": {"type": "json_schema", "schema": json_schema()}},
                betas=["server-side-fallback-2026-07-01"],
                fallbacks="default",
                messages=[{"role": "user", "content": content}],
            )
        except a.AuthenticationError as e:
            raise ExtractionError("API kimlik bilgisi yok/geçersiz (ANTHROPIC_API_KEY ya da `ant auth login`).") from e
        except a.RateLimitError as e:
            raise ExtractionError("API hız sınırı aşıldı; sonra tekrar deneyin.") from e
        except a.APIStatusError as e:
            raise ExtractionError(f"API hatası ({e.status_code}): {e.message}") from e
        except a.APIConnectionError as e:
            raise ExtractionError("API'ye bağlanılamadı.") from e
        except a.AnthropicError as e:  # ör. kimlik bilgisi hiç yok
            raise ExtractionError(f"API istemcisi hatası: {e}") from e

        if response.stop_reason == "refusal":
            raise ExtractionError("Model isteği reddetti.")
        if response.stop_reason == "max_tokens":
            raise ExtractionError("Model çıktısı yarıda kesildi (max_tokens).")
        text = next((b.text for b in response.content if b.type == "text"), None)
        if text is None:
            raise ExtractionError("Modelden metin yanıtı gelmedi.")
        try:
            return EK1Extraction.model_validate_json(text)
        except ValueError as e:
            raise ExtractionError(f"Model çıktısı şemaya uymuyor: {e}") from e


# Çalışırken üretilen demo belgelerinin okumaları (sha256 → çıktı); yalnız sahte sağlayıcı kullanır.
HAZIR_OKUMALAR: dict[str, EK1Extraction] = {}


class FakeExtractor:
    """PDF'in sha256'sına karşılık hazır çıktı döndürür (sahte veri seti / testler)."""

    name = "fake"

    def __init__(self, answers: dict[str, EK1Extraction] | None = None, folder: Path | None = None):
        self.answers = dict(answers or {})
        if folder:
            for f in folder.glob("*.extraction.json"):
                meta = json.loads(f.read_text(encoding="utf-8"))
                self.answers[meta["pdf_sha256"]] = EK1Extraction.model_validate(meta["extraction"])

    def extract(self, pages: list[PageImage], pdf_sha256: str) -> EK1Extraction:
        answer = self.answers.get(pdf_sha256) or HAZIR_OKUMALAR.get(pdf_sha256)
        if answer is None:
            raise ExtractionError("Sahte sağlayıcıda bu belge için hazır çıktı yok.")
        return answer


def get_extractor() -> Extractor:
    provider = os.getenv("STAJ_LLM_PROVIDER", "claude")
    if provider == "fake":
        folder = os.getenv("STAJ_FAKE_DIR")
        return FakeExtractor(folder=Path(folder) if folder else None)
    if provider == "gemini":
        from .gemini import GeminiExtractor

        return GeminiExtractor()
    return ClaudeExtractor()
