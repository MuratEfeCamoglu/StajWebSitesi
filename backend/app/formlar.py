"""Sitede doldurulan bilgilerden resmî EK-1, EK-2 (PDF) ve EK-3 (Excel) üretimi.

Resmî şablonlar (data/kaynak) değiştirilmeden kullanılır: form alanlarının yerine metin yazılır, alanlar kaldırılır.
Şablondaki alan adları anlamsız (fill_2, gg…); eşleme her alanın sayfadaki yerine bakılarak çıkarıldı.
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


def _write(page: pymupdf.Page, font: pymupdf.Font, rect: pymupdf.Rect, text: str, center: bool) -> None:
    """Metni alana sığacak en büyük puntoyla (en çok 10) yazar; gerekirse satırlara böler."""
    size = 10.0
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
        page.insert_text((x, y), ln, fontsize=size, fontname="staj")
        y += size * 1.1


def _fill(template: str, values: dict[str, str], centered: frozenset[str] = frozenset()) -> bytes:
    font = pymupdf.Font(FONT)
    with pymupdf.open(KAYNAK / template) as doc:
        page = doc[0]
        rects = {}
        widget = page.first_widget
        while widget:
            rects[widget.field_name] = pymupdf.Rect(widget.rect)
            widget = page.delete_widget(widget)
        page.insert_font(fontname="staj", fontbuffer=font.buffer)
        for name, text in values.items():
            if text:
                _write(page, font, rects[name], text, name in centered)
        return doc.tobytes(garbage=3, deflate=True)


def ek1_pdf(f: FormVerisi, user: User, tc: str, ucretli: bool) -> bytes:
    e = ek1_fields(f, user, tc, ucretli)
    return _fill("ek1_yaz_staji_kabul_formu.pdf", {
        "fill_2": f"{tc} / {f.uyruk}", "fill_4": e.ad_soyad, "fill_5": f"{f.dogum_tarihi:%d-%m-%Y}",
        "fill_3": f.onceki_stajlar or "Yok", "fill_6": e.ogrenci_no or "",
        "EPosta Adresi Telefon No": f"{e.ogrenci_eposta} / {e.ogrenci_telefon}",
        "fill_8": e.firma_adi, "fill_9": e.yurt_disi, "fill_10": e.faaliyet_alani, "fill_11": e.baslama_tarihi,
        "Telefon No": e.firma_telefon, "fill_13": e.bitis_tarihi, "Faks No": f.firma_faks,
        "EPosta Adresi": e.firma_eposta, "fill_15": f"{f.staj_turu} / {f.staj_gun_sayisi} gün",
        "fill_17": e.calisan_sayisi, "fill_18": e.cumartesi, "fill_19": e.muhendis_sayisi, "fill_20": e.ucret,
        "fill_21": e.yetkili_ad_soyad, "fill_22": e.yetkili_unvan, "EPosta adresi": e.yetkili_eposta,
        "Telefon No_2": e.yetkili_telefon, "rregrgr": e.ogrenci_onay_tarihi,
    })


def _tl(value: float) -> str:
    return f"{value:,.2f}".translate(str.maketrans(",.", ".,"))


def ek2_pdf(f: FormVerisi, user: User, tc: str) -> bytes:
    a, b = f.baslama_tarihi, f.bitis_tarihi
    iban = iban_duzenle(f.iban)
    return _fill("ek2_issizlik_fonu_bilgi_formu.pdf", {
        "Text1": f"{a:%d}", "Text2": f"{a:%m}", "Text3": f"{a:%y}",
        "Text111": f"{b:%d}", "Text222": f"{b:%m}", "Text333": f"{b:%y}",
        "fill_3": user.ad_soyad, "TC Kimlik No": tc, "fill_5": f"{f.dogum_tarihi:%d-%m-%Y}",
        "fill_6": user.ogrenci_no or "", "Bölüm": BOLUM, "Telefon ve EPosta": f"{f.telefon} / {user.email}",
        "Öğrenci Ad Soyad İmza": user.ad_soyad, "gg": _t(f.onay_tarihi),
        "Firma Kaşe–Yetkili Ad Soyad İmza": f.yetkili_ad_soyad, "nıbgb": "…/…/20…",
        "fill_9": f.vergi_no, "Vergi Dairesi": f.vergi_dairesi, "fill_11": f.firma_adi,
        "fill_12": str(f.calisan_sayisi), "TelFax": " / ".join(filter(None, (f.firma_telefon, f.firma_faks))),
        "Adres": f.firma_adresi, "fill_15": f.banka, "İBAN": " ".join(iban[i:i + 4] for i in range(0, len(iban), 4)),
        "TL Rakamla": _tl(f.ucret or 0), "Tarih32_af_date": _t(a), "Tarih33_af_date": _t(b),
        "fill_2": str(f.staj_gun_sayisi), "fill_24": user.ad_soyad, "Tarih_2": "…/…/20…",
    }, frozenset({"Öğrenci Ad Soyad İmza", "gg", "Firma Kaşe–Yetkili Ad Soyad İmza", "nıbgb", "fill_24", "Tarih_2",
                  "Text1", "Text2", "Text3", "Text111", "Text222", "Text333"}))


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
