"""Sitede doldurulan bilgilerden resmî EK-1, EK-2 (PDF) ve EK-3 (Excel) üretimi.

Resmî şablonların (data/kaynak) boş PDF'i üstüne, tablo hücrelerinin yerine metin yazılır.
İmza/kaşe kutuları ve firmanın imza tarihi elle doldurulmak üzere boş kalır.
"""

from __future__ import annotations

import io
import re
from datetime import date
from pathlib import Path

import openpyxl
import pymupdf

from .audit import AuditContext, EK1Fields, Verdict, evaluate_all
from .audit import validators as v
from .models import User
from .schemas import FormVerisi

KAYNAK = Path(__file__).resolve().parents[1] / "data" / "kaynak"
BOLUM = "Bilgisayar Mühendisliği"
FONT = "tiro"  # Times; Türkçe harfleri içerir
# Teslim süresi ve staj dönemi: komisyon değerlendirir, form doldurmayı engellemez.
UYARI_KURALLARI = {21, 26}


def _t(d: date) -> str:
    return f"{d:%d.%m.%Y}"


def _eh(value: bool) -> str:
    return "E" if value else "H"


def iban_duzenle(value: str) -> str:
    return re.sub(r"\s", "", value).upper()


def iban_gecerli(value: str) -> bool:
    s = iban_duzenle(value)
    if not re.fullmatch(r"TR\d{24}", s):
        return False
    return int("".join(str(int(c, 36)) for c in s[4:] + s[:4])) % 97 == 1


def ek1_fields(f: FormVerisi, user: User, tc: str, ucretli: bool) -> EK1Fields:
    return EK1Fields(
        ogrenci_no=user.ogrenci_no, ad_soyad=user.ad_soyad, tc_kimlik=tc, uyruk=f.uyruk,
        ogrenci_eposta=user.email, ogrenci_telefon=f.telefon,
        firma_adi=f.firma_adi, faaliyet_alani=f.faaliyet_alani, firma_telefon=f.firma_telefon,
        firma_eposta=f.firma_eposta, calisan_sayisi=str(f.calisan_sayisi),
        muhendis_sayisi=f"{f.muhendis_sayisi} {f.muhendis_alani}", yurt_disi=_eh(f.yurt_disi),
        baslama_tarihi=_t(f.baslama_tarihi), bitis_tarihi=_t(f.bitis_tarihi), cumartesi=_eh(f.cumartesi),
        ucret=_eh(ucretli), staj_gun_sayisi=str(f.staj_gun_sayisi),
        yetkili_ad_soyad=f.yetkili_ad_soyad, yetkili_unvan=f.yetkili_unvan, yetkili_eposta=f.yetkili_eposta,
        yetkili_telefon=f.yetkili_telefon, ogrenci_onay_tarihi=_t(f.onay_tarihi),
    )


def denetle(f: FormVerisi, user: User, tc: str, ucretli: bool, today: date) -> tuple[list[str], list[str]]:
    """(hatalar, uyarılar): yüklenince çalışacak kural motorunun aynısı, form indirilmeden önce."""
    # Form ileri bir imza tarihiyle hazırlanabilir; teslim süresi o güne göre denetlenir.
    ctx = AuditContext(upload_date=max(today, f.onay_tarihi))
    bad = [r for r in evaluate_all(ek1_fields(f, user, tc, ucretli), ctx) if r.verdict == Verdict.YANLIS]
    hatalar = [r.reason for r in bad if r.rule_no not in UYARI_KURALLARI]
    uyarilar = [r.reason for r in bad if r.rule_no in UYARI_KURALLARI]
    if f.dogum_tarihi >= today:
        hatalar.append("Doğum tarihi geçmişte olmalı.")
    if ucretli:
        if not re.fullmatch(r"\d{10,11}", f.vergi_no):
            hatalar.append("Vergi numarası 10 (şahıs firmasında 11) haneli olmalı.")
        for value, ad in ((f.vergi_dairesi, "Vergi dairesi"), (f.firma_adresi, "Firma adresi"), (f.banka, "Banka / şube")):
            if v.is_blank(value):
                hatalar.append(f"{ad} boş.")
        if not iban_gecerli(f.iban):
            hatalar.append("IBAN geçersiz (TR + 24 rakam).")
        if f.ucret is None:
            hatalar.append("Stajyere ödenecek ücret boş.")
    return hatalar, uyarilar


# --- PDF ----------------------------------------------------------------------

def _lines(font: pymupdf.Font, text: str, width: float, size: float) -> list[str]:
    lines = [""]
    for word in text.split():
        trial = f"{lines[-1]} {word}".strip()
        if lines[-1] and font.text_length(trial, size) > width:
            lines.append(word)
        else:
            lines[-1] = trial
    return lines


def _write(page: pymupdf.Page, font: pymupdf.Font, rect: pymupdf.Rect, text: str, center: bool,
           color: tuple = (0, 0, 0), max_size: float = 10.0) -> None:
    """Metni alana sığacak en büyük puntoyla yazar; gerekirse satırlara böler."""
    size = max_size
    while True:
        lines = _lines(font, text, rect.width - 4, size)
        fits = (len(lines) * size * 1.1 <= rect.height
                and all(font.text_length(ln, size) <= rect.width - 4 for ln in lines))
        if fits or size <= 3.5:
            break
        size -= 0.25
    y = rect.y0 + (rect.height - len(lines) * size * 1.1) / 2 + size * 0.88
    for ln in lines:
        x = rect.x0 + 2 + ((rect.width - 4 - font.text_length(ln, size)) / 2 if center else 0)
        page.insert_text((x, y), ln, fontsize=size, fontname="staj", color=color)
        y += size * 1.1


def _fill(template: str, values: dict[str, str], cells: dict[str, tuple], erase: tuple = (),
          centered: frozenset[str] = frozenset()) -> bytes:
    """values: alan → metin; cells: alan → sayfadaki dikdörtgen; erase: üstüne yazılacak noktalı yer tutucular."""
    font = pymupdf.Font(FONT)
    with pymupdf.open(KAYNAK / template) as doc:
        page = doc[0]
        for r in erase:
            page.add_redact_annot(pymupdf.Rect(r), fill=False)
        if erase:
            page.apply_redactions(graphics=pymupdf.PDF_REDACT_LINE_ART_NONE)
        page.insert_font(fontname="staj", fontbuffer=font.buffer)
        for name, text in values.items():
            if text:
                _write(page, font, pymupdf.Rect(cells[name]), text, name in centered)
        return doc.tobytes(garbage=3, deflate=True)


# Alan yerleri (pt): KDYS.FR.0296 rev. 01 ve KDYS.FR.0298 rev. 02. Şablon yenilenirse bunlar da kontrol edilmeli.
_A, _B, _C, _D, _E = (158, 277), (400, 559), (143, 260), (433, 559), (121, 382)
EK1_ALAN = {
    "bolum": (108, 164, 162, 176),
    **{ad: (x0, y0, x1, y1) for ad, (x0, x1), y0, y1 in (
        ("tc", _A, 234, 248), ("ad", _A, 248, 263), ("dogum", _A, 263, 286), ("no", _A, 287, 301),
        ("onceki", _B, 234, 286), ("iletisim", _B, 287, 301),
        ("firma", _C, 313, 332), ("faaliyet", _C, 332, 346), ("firma_tel", _C, 347, 361), ("faks", _C, 362, 376),
        ("firma_eposta", _C, 376, 391), ("calisan", _C, 391, 405), ("muhendis", _C, 406, 429),
        ("yurt_disi", _D, 313, 332), ("baslama", _D, 332, 346), ("bitis", _D, 347, 361), ("tur", _D, 362, 391),
        ("cumartesi", _D, 391, 405), ("ucret", _D, 406, 429),
        ("yetkili", (121, 559), 441, 455), ("unvan", _E, 456, 470), ("yetkili_eposta", _E, 471, 485),
        ("yetkili_tel", _E, 485, 500), ("onay", (64, 140), 637, 649))},
}
_S, _W = (215, 540), (253, 540)
EK2_ALAN = {
    "aralik": (419, 107, 512, 119), "eposta": (353, 287, 540, 299), "telefon": (215, 287, 317, 299),
    "ogrenci_imza": (292, 311, 541, 324), "ogrenci_tarih": (292, 324, 541, 335), "firma_imza": (292, 348, 541, 361),
    "ucret": (253, 650, 436, 676), "baslama": (265, 677, 325, 703), "bitis": (346, 677, 406, 703),
    "stajyer": (61, 743, 287, 757),
    **{ad: (x0, y0, x1, y1) for ad, (x0, x1), y0, y1 in (
        ("ad", _S, 220, 232), ("tc", _S, 232, 244), ("dogum", _S, 244, 262), ("no", _S, 262, 274), ("bolum", _S, 274, 286),
        ("vergi_no", _W, 411, 436), ("sgk_no", _W, 437, 463), ("vergi_dairesi", _W, 464, 490), ("firma", _W, 490, 516),
        ("calisan", _W, 517, 543), ("tel", _W, 543, 570), ("adres", _W, 570, 596), ("banka", _W, 597, 623),
        ("iban", _W, 623, 649), ("gun", _W, 703, 729))},
}


def ek1_pdf(f: FormVerisi, user: User, tc: str, ucretli: bool) -> bytes:
    e = ek1_fields(f, user, tc, ucretli)
    return _fill("ek1_yaz_staji_kabul_formu.pdf", {
        "bolum": BOLUM.split()[0], "tc": f"{tc} / {f.uyruk}", "ad": e.ad_soyad, "dogum": f"{f.dogum_tarihi:%d-%m-%Y}",
        "onceki": f.onceki_stajlar or "Yok", "no": e.ogrenci_no or "",
        "iletisim": f"{e.ogrenci_eposta} / {e.ogrenci_telefon}",
        "firma": e.firma_adi, "yurt_disi": e.yurt_disi, "faaliyet": e.faaliyet_alani, "baslama": e.baslama_tarihi,
        "firma_tel": e.firma_telefon, "bitis": e.bitis_tarihi, "faks": f.firma_faks,
        "firma_eposta": e.firma_eposta, "tur": f"{f.staj_turu} / {f.staj_gun_sayisi} gün",
        "calisan": e.calisan_sayisi, "cumartesi": e.cumartesi, "muhendis": e.muhendis_sayisi, "ucret": e.ucret,
        "yetkili": e.yetkili_ad_soyad, "unvan": e.yetkili_unvan, "yetkili_eposta": e.yetkili_eposta,
        "yetkili_tel": e.yetkili_telefon, "onay": e.ogrenci_onay_tarihi,
    }, EK1_ALAN, erase=((49, 166, 160, 174),), centered=frozenset({"bolum"}))


def _tl(value: float) -> str:
    return f"{value:,.2f}".translate(str.maketrans(",.", ".,"))


def ek2_pdf(f: FormVerisi, user: User, tc: str) -> bytes:
    a, b = _t(f.baslama_tarihi), _t(f.bitis_tarihi)
    iban = iban_duzenle(f.iban)
    return _fill("ek2_issizlik_fonu_bilgi_formu.pdf", {
        "aralik": f"{a} - {b}", "ad": user.ad_soyad, "tc": tc, "dogum": f"{f.dogum_tarihi:%d-%m-%Y}",
        "no": user.ogrenci_no or "", "bolum": BOLUM, "telefon": f.telefon, "eposta": user.email,
        "ogrenci_imza": user.ad_soyad, "ogrenci_tarih": _t(f.onay_tarihi), "firma_imza": f.yetkili_ad_soyad,
        "vergi_no": f.vergi_no, "sgk_no": f.sgk_no, "vergi_dairesi": f.vergi_dairesi, "firma": f.firma_adi,
        "calisan": str(f.calisan_sayisi), "tel": " / ".join(filter(None, (f.firma_telefon, f.firma_faks))),
        "adres": f.firma_adresi, "banka": f.banka, "iban": " ".join(iban[i:i + 4] for i in range(0, len(iban), 4)),
        "ucret": _tl(f.ucret or 0), "baslama": a, "bitis": b, "gun": str(f.staj_gun_sayisi), "stajyer": user.ad_soyad,
    }, EK2_ALAN, erase=((421, 110, 509, 117), (399, 326, 434, 333), (254, 625, 280, 648), (258, 660, 435, 667),
                        (267, 687, 311, 694), (347, 687, 392, 694)),
        centered=frozenset({"aralik", "ogrenci_imza", "ogrenci_tarih", "firma_imza", "stajyer"}))


# --- Excel --------------------------------------------------------------------

def ek3_xlsx(f: FormVerisi, user: User, tc: str) -> bytes:
    wb = openpyxl.load_workbook(KAYNAK / "ek3_issizlik_fonu.xlsx")
    ws = wb.active
    row = [1, user.ad_soyad, tc, BOLUM, user.ogrenci_no, f.telefon, f"{f.dogum_tarihi:%d-%m-%Y}",
           "Dahil" if f.cumartesi else "Değil", _t(f.baslama_tarihi), _t(f.bitis_tarihi), f.staj_gun_sayisi,
           user.email, f.staj_turu, f.firma_adi, f.firma_adresi, f.calisan_sayisi, f.yetkili_telefon,
           f.vergi_no, f.vergi_dairesi, f.banka, iban_duzenle(f.iban)]
    for col, value in enumerate(row, start=1):
        cell = ws.cell(row=3, column=col, value=value)
        if isinstance(value, str):
            cell.data_type = "s"  # "=" ile başlayan girdi formül sayılmasın
    out = io.BytesIO()
    wb.save(out)
    return out.getvalue()
