"""Modelle karar verilen maddeler: 0, 9, 10, 25 (model) ve 19, 20, 22 (model + PDF incelemesi)."""

from __future__ import annotations

from dataclasses import dataclass, field

from ..audit import RuleResult, Verdict
from ..audit import validators as v
from .pdf import EmbeddedImage, PageImage, overlaps, pixel_box_to_points
from .schema import EK1Extraction, EvetHayir, IslakIsaret, Karar, Kutu, ModelKarari

TITLES = {
    0: "Belge EK-1 yaz stajı formu mu?",
    9: "Firma çalışan sayısı girilmiş mi?",
    10: "Mühendis sayısı ve alanları girilmiş mi?",
    19: "Kaşe var mı, ıslak mı, resim olarak yapıştırılmamış mı?",
    20: "Yetkilinin imzası var mı, ıslak mı, resim olarak yapıştırılmamış mı?",
    22: "Öğrenci imzası var mı, ıslak mı, resim olarak yapıştırılmamış mı?",
    25: "Form başlık kutusundaki bilgiler değiştirilmemiş mi?",
}
MODEL_RULE_NUMBERS = sorted(TITLES)

# Madde 25: formun iki geçerli sürümü (None = boş olmalı).
FORM_VERSIONS = {
    "ilk sürüm": {"dokuman_no": "KDYS.FR.0296", "ilk_yayin_tarihi": "19.03.2025",
                  "revizyon_tarihi": None, "revizyon_no": "00", "sayfa_no": "1/1"},
    "güncel sürüm": {"dokuman_no": "KDYS.FR.0296", "ilk_yayin_tarihi": "19.03.2025",
                     "revizyon_tarihi": "08.07.2026", "revizyon_no": "01", "sayfa_no": "1/1"},
}

_VERDICT = {Karar.DOGRU: Verdict.DOGRU, Karar.YANLIS: Verdict.YANLIS, Karar.BELIRSIZ: Verdict.BELIRSIZ}


@dataclass
class MarkCheck:
    """Bir işaretin (kaşe/imza) yerine düşen küçük gömülü resimler."""

    area_found: bool = False
    pasted: list[EmbeddedImage] = field(default_factory=list)


@dataclass
class PdfFindings:
    scanned: bool = False
    kase: MarkCheck = field(default_factory=MarkCheck)
    yetkili_imza: MarkCheck = field(default_factory=MarkCheck)
    ogrenci_imza: MarkCheck = field(default_factory=MarkCheck)


def inspect_boxes(ex: EK1Extraction, pages: list[PageImage], images: list[EmbeddedImage]) -> PdfFindings:
    """İşaretin kendi yeri (yoksa içinde durduğu kutu) ile çakışan gömülü resimleri bulur."""
    small = [i for i in images if not i.full_page]

    def check(mark: IslakIsaret, box: Kutu | None) -> MarkCheck:
        area = mark.konum or box
        if area is None or not (1 <= area.sayfa <= len(pages)):
            return MarkCheck()
        pts = pixel_box_to_points(area, pages[area.sayfa - 1])
        return MarkCheck(True, [i for i in small if i.page == area.sayfa and overlaps(i.bbox, pts)])

    return PdfFindings(
        scanned=any(i.full_page for i in images),
        kase=check(ex.yetkili_kase, ex.imza_kase_kutusu),
        yetkili_imza=check(ex.yetkili_imza, ex.imza_kase_kutusu),
        ogrenci_imza=check(ex.ogrenci_imza, ex.ogrenci_onay_kutusu),
    )


def _from_model(no: int, k: ModelKarari) -> RuleResult:
    return RuleResult(no, TITLES[no], _VERDICT[k.karar], f"Model: {k.gerekce}")


def _norm(value: str | None) -> str | None:
    if v.is_blank(value):
        return None
    return " ".join(value.split()).upper()


def rule_25(ex: EK1Extraction) -> RuleResult:
    read = {k: _norm(getattr(ex.baslik_kutusu, k)) for k in FORM_VERSIONS["ilk sürüm"]}
    if all(val is None for val in read.values()):
        return _from_model(25, ex.kural_25_baslik_kutusu)  # kutu okunamadı → modelin kararı
    for name, expected in FORM_VERSIONS.items():
        if all(read[k] == _norm(val) for k, val in expected.items()):
            return RuleResult(25, TITLES[25], Verdict.DOGRU, f"Başlık kutusu formun {name}ü ile aynı.")
    shown = ", ".join(f"{k}={read[k] or 'boş'}" for k in read)
    return RuleResult(25, TITLES[25], Verdict.YANLIS,
                      f"Başlık kutusu iki geçerli sürümden hiçbirine uymuyor ({shown}).")


def _mark_rule(no: int, what: str, mark: IslakIsaret, pdf: MarkCheck, scanned: bool) -> RuleResult:
    box_found, pasted = pdf.area_found, pdf.pasted
    notes = [f"Model: {mark.gerekce}"]
    if scanned and not pasted:
        notes.append("Taranmış belge: PDF yapısından resim eklenip eklenmediği anlaşılamaz.")
    elif not box_found:
        notes.append("İşaretin/kutunun yeri bulunamadı, PDF incelemesi yapılamadı.")

    if not mark.var:
        return RuleResult(no, TITLES[no], Verdict.YANLIS, f"{what} ilgili kutuda yok. " + " ".join(notes))
    if pasted:
        model_says_wet = mark.islak == EvetHayir.EVET and mark.resim_gibi_yapistirilmis == EvetHayir.HAYIR
        msg = f"Kutuda PDF'e ayrı resim olarak eklenmiş {len(pasted)} görüntü var."
        if model_says_wet:  # PDF ile model çelişiyor → komisyon baksın
            return RuleResult(no, TITLES[no], Verdict.BELIRSIZ, f"{msg} Model ise {what.lower()} için ıslak diyor. "
                              + " ".join(notes))
        return RuleResult(no, TITLES[no], Verdict.YANLIS, f"{msg} " + " ".join(notes))
    if mark.islak == EvetHayir.HAYIR:
        return RuleResult(no, TITLES[no], Verdict.YANLIS, f"{what} ıslak değil. " + " ".join(notes))
    if mark.resim_gibi_yapistirilmis == EvetHayir.EVET:
        return RuleResult(no, TITLES[no], Verdict.YANLIS, f"{what} resim olarak yapıştırılmış görünüyor. "
                          + " ".join(notes))
    if EvetHayir.BELIRSIZ in (mark.islak, mark.resim_gibi_yapistirilmis):
        return RuleResult(no, TITLES[no], Verdict.BELIRSIZ, " ".join(notes))
    return RuleResult(no, TITLES[no], Verdict.DOGRU, f"{what} var, ıslak, yapıştırılmamış. " + " ".join(notes))


def evaluate_model_rules(ex: EK1Extraction, pdf: PdfFindings) -> list[RuleResult]:
    return [
        _from_model(0, ex.kural_0_belge_turu),
        _from_model(9, ex.kural_9_calisan_sayisi),
        _from_model(10, ex.kural_10_muhendis_sayisi),
        _mark_rule(19, "Kaşe", ex.yetkili_kase, pdf.kase, pdf.scanned),
        _mark_rule(20, "Yetkili imzası", ex.yetkili_imza, pdf.yetkili_imza, pdf.scanned),
        _mark_rule(22, "Öğrenci imzası", ex.ogrenci_imza, pdf.ogrenci_imza, pdf.scanned),
        rule_25(ex),
    ]
