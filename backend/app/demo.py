"""Demo öğrenci: hazır form bilgileri ve temsilî imzalı/kaşeli EK-1, EK-2, sicil fişi (gerçek kişi ya da firma yok).

Belgeler öğrencinin kayıtlı formundan üretilir; formda ne yazıyorsa belgede de o görünür.
"""

from __future__ import annotations

import math
import random
from dataclasses import asdict

import pymupdf

from . import formlar
from .ai.model_rules import FORM_VERSIONS
from .ai.pdf import render_pages
from .ai.schema import EK1Extraction
from .models import User
from .schemas import FormVerisi

DEMO_OGRENCI = "ogrenci@ornek.edu.tr"
TC = "10000000146"  # algoritmaya uygun, sahte
DEFTER = formlar.KAYNAK.parent / "fake_defter" / "defter_temiz.pdf"

# Firma adı, staj ve onay tarihleri başvurudan gelir.
FORM = {
    "uyruk": "T.C.", "dogum_tarihi": "2004-05-09", "telefon": "0532 123 45 67",
    "faaliyet_alani": "Yazılım geliştirme", "firma_telefon": "0216 234 34 10", "firma_faks": "0216 234 34 11",
    "firma_eposta": "info@ornekyazilim.com", "calisan_sayisi": 50, "muhendis_sayisi": 10,
    "muhendis_alani": "Bilgisayar", "yurt_disi": False, "cumartesi": False,
    "staj_turu": "Yazılım stajı", "staj_gun_sayisi": 20,
    "yetkili_ad_soyad": "Hüseyin Güneş", "yetkili_unvan": "Genel Müdür",
    "yetkili_eposta": "huseyin@ornekyazilim.com", "yetkili_telefon": "0216 234 34 10",
    "vergi_no": "1234567890", "sgk_no": "26201 1234567 010", "vergi_dairesi": "Karesi",
    "firma_adresi": "Örnek Mah. 1. Sk. No:2 Karesi/Balıkesir", "banka": "Örnek Bank / Karesi",
    "iban": "TR33 0006 1005 1978 6457 8413 26", "ucret": 12500,
}

INK, STAMP = (0.12, 0.2, 0.65), (0.45, 0.2, 0.6)
_R = pymupdf.Rect
# İmza/kaşe yerleri (pt), formlar.py'deki şablonlarla aynı sayfa düzeni.
EK1_KUTU, EK1_ONAY = _R(383, 456, 559, 500), _R(34, 531, 292, 648)
EK1_KASE, EK1_YETKILI, EK1_OGRENCI = _R(505, 457, 547, 499), _R(436, 461, 500, 495), _R(170, 625, 270, 647)


def demo_mi(user: User) -> bool:
    return user.email == DEMO_OGRENCI


def _imza(page: pymupdf.Page, r: pymupdf.Rect, seed: int) -> None:
    """Kalınlığı değişen eğrilerle, r'nin içinde kalan imza."""
    rnd = random.Random(seed)
    adim, h, orta = r.width / 6, r.height, r.y0 + r.height / 2
    p = pymupdf.Point(r.x0, orta)
    for i in range(1, 7):
        q = pymupdf.Point(r.x0 + adim * i, orta + rnd.uniform(-0.12, 0.12) * h)
        page.draw_bezier(p, (p.x + adim * 0.3, orta - rnd.uniform(0.3, 0.6) * h),
                         (q.x - adim * 0.3, orta + rnd.uniform(0.3, 0.6) * h), q, color=INK, width=rnd.uniform(0.6, 1.5))
        p = q
    page.draw_line((r.x0, r.y1 - h * 0.12), (r.x1, r.y1 - h * 0.25), color=INK, width=0.7)


def _kase(page: pymupdf.Page, r: pymupdf.Rect, firma: str) -> None:
    c, yaricap = (r.tl + r.br) / 2, r.width / 2 - 1
    page.draw_circle(c, yaricap, color=STAMP, width=1.3)
    page.draw_circle(c, yaricap - 2.5, color=STAMP, width=0.5)
    ic = _R(c.x - yaricap * 0.75, c.y - yaricap * 0.6, c.x + yaricap * 0.75, c.y + yaricap * 0.6)
    formlar._write(page, pymupdf.Font(formlar.FONT), ic, firma, True, color=STAMP, max_size=6)


def _ac(pdf: bytes) -> tuple[pymupdf.Document, pymupdf.Page]:
    doc = pymupdf.open(stream=pdf, filetype="pdf")
    page = doc[0]
    page.insert_font(fontname="staj", fontbuffer=pymupdf.Font(formlar.FONT).buffer)
    page.insert_text((40, 838), "DEMO: sahte verilerle üretildi, imza ve kaşe temsilîdir.", fontsize=7,
                     fontname="staj", color=(0.45, 0.45, 0.45))
    return doc, page


def imzali_ek1(f: FormVerisi, user: User, ucretli: bool) -> tuple[bytes, EK1Extraction]:
    """İmzalı EK-1 ve sahte YZ sağlayıcısının bu belge için vereceği okuma."""
    doc, page = _ac(formlar.ek1_pdf(f, user, TC, ucretli))
    with doc:
        _kase(page, EK1_KASE, f.firma_adi)
        _imza(page, EK1_YETKILI, 3)
        _imza(page, EK1_OGRENCI, 7)
        pdf = doc.tobytes(garbage=3, deflate=True)

    scale = render_pages(pdf, max_pages=1)[0].scale

    def kutu(r: pymupdf.Rect) -> dict:
        return {"sayfa": 1, "x0": math.floor(r.x0 * scale), "y0": math.floor(r.y0 * scale),
                "x1": math.ceil(r.x1 * scale), "y1": math.ceil(r.y1 * scale)}

    def isaret(ad: str, r: pymupdf.Rect) -> dict:
        return {"var": True, "islak": "evet", "resim_gibi_yapistirilmis": "hayır",
                "gerekce": f"{ad} mürekkep izi gibi, çizgi kalınlığı değişiyor.", "konum": kutu(r)}

    def dogru(gerekce: str) -> dict:
        return {"karar": "doğru", "gerekce": gerekce}

    alanlar = asdict(formlar.ek1_fields(f, user, TC, ucretli)) | {"yetkili_kase_metni": f.firma_adi}
    okuma = EK1Extraction.model_validate({
        "alanlar": alanlar,
        "kural_0_belge_turu": dogru("Sağ üstte EK-1, başlıkta Zorunlu Staj Kabul Formu (Yaz stajı)."),
        "kural_9_calisan_sayisi": dogru(f"Çalışan sayısı {f.calisan_sayisi}."),
        "kural_10_muhendis_sayisi": dogru(f"Mühendis: {f.muhendis_sayisi} {f.muhendis_alani}."),
        "kural_25_baslik_kutusu": dogru("Başlık kutusu sürümle aynı."),
        "baslik_kutusu": FORM_VERSIONS["güncel sürüm"],
        "yetkili_kase": isaret("Kaşe", EK1_KASE),
        "yetkili_imza": isaret("Yetkili imzası", EK1_YETKILI),
        "ogrenci_imza": isaret("Öğrenci imzası", EK1_OGRENCI),
        "imza_kase_kutusu": kutu(EK1_KUTU),
        "ogrenci_onay_kutusu": kutu(EK1_ONAY),
    })
    return pdf, okuma


def imzali_ek2(f: FormVerisi, user: User) -> bytes:
    doc, page = _ac(formlar.ek2_pdf(f, user, TC))
    tarihler = [_R(395, 386, 437, 395), _R(143, 767, 205, 777), _R(383, 768, 446, 778)]
    with doc:
        for r in tarihler:
            page.add_redact_annot(r, fill=False)
        page.apply_redactions(graphics=pymupdf.PDF_REDACT_LINE_ART_NONE)
        for r in tarihler:
            formlar._write(page, pymupdf.Font(formlar.FONT), r + (-5, -1, 5, 1), formlar._t(f.onay_tarihi), True)
        _imza(page, _R(465, 309, 535, 333), 7)
        _imza(page, _R(80, 755, 150, 777), 7)
        for kase, imza in ((_R(490, 345, 534, 389), _R(310, 361, 395, 389)), (_R(490, 737, 532, 779), _R(300, 750, 380, 776))):
            _kase(page, kase, f.firma_adi)
            _imza(page, imza, 3)
        return doc.tobytes(garbage=3, deflate=True)


def sicil_fisi(f: FormVerisi, user: User) -> bytes:
    """Doldurulmuş sicil fişi: data/kaynak/staj_sicil_fisi.docx'teki alanlar, amirin notları ve imzası."""
    sayfa = pymupdf.open()
    sayfa.new_page(width=595, height=842)
    doc, page = _ac(sayfa.tobytes())
    sayfa.close()
    font = pymupdf.Font(formlar.FONT)
    sol, sag, orta = 60, 535, 300

    def yaz(x0: float, y: float, x1: float, metin: str, ortala: bool = False) -> None:
        formlar._write(page, font, _R(x0, y, x1, y + 20), metin, ortala, max_size=11)

    def tablo(y: float, satirlar: list[tuple[str, str]], bolme: float) -> float:
        for ad, deger in satirlar:
            page.draw_rect(_R(sol, y, sag, y + 24), width=0.6)
            page.draw_line((bolme, y), (bolme, y + 24), width=0.6)
            yaz(sol + 6, y + 2, bolme - 4, ad)
            yaz(bolme + 6, y + 2, sag - 6, deger)
            y += 24
        return y

    with doc:
        for i, metin in enumerate(["-GİZLİ-", "T.C. BALIKESİR ÜNİVERSİTESİ", "MÜHENDİSLİK FAKÜLTESİ",
                                   "BİLGİSAYAR MÜHENDİSLİĞİ BÖLÜMÜ", "STAJ SİCİL FİŞİ"]):
            yaz(sol, 40 + 20 * i, sag, metin, True)
        yaz(sol, 156, sag, "ÖĞRENCİNİN")
        y = tablo(178, [
            ("Adı-Soyadı", user.ad_soyad), ("Öğrenci No", user.ogrenci_no or ""), ("İşletme Adı", f.firma_adi),
            ("Staj Konusu", f.staj_turu), ("Çalıştığı Kısımlar", f.faaliyet_alani),
            ("Staj Tarihleri", f"{formlar._t(f.baslama_tarihi)} - {formlar._t(f.bitis_tarihi)}"),
        ], 200)
        yaz(sol, y + 18, sag, "AMİRİN DEĞERLENDİRMESİ")
        yaz(sol, y + 36, sag, "A (Pekiyi - 4)   B (İyi - 3)   C (Orta - 2)   D (Başarısız - 1)")
        y = tablo(y + 60, [
            ("Devam Durumu", "A"), ("Sorumluluk Duygusu", "A"), ("İşi Vaktinde ve Tam Yapma", "B"),
            ("Grup Çalışmasına Yatkınlık", "A"), ("Kendisini Geliştirme İsteği", "A"),
        ], orta)
        yaz(sol, y + 18, sag, "AMİRİN")
        y = tablo(y + 40, [("Adı-Soyadı", f.yetkili_ad_soyad), ("Unvanı", f.yetkili_unvan)], 200)
        yaz(sol, y + 14, 200, "Kaşe ve İmza")
        _kase(page, _R(230, y + 12, 300, y + 82), f.firma_adi)
        _imza(page, _R(320, y + 25, 430, y + 65), 3)
        doc.subset_fonts()
        return doc.tobytes(garbage=3, deflate=True)
