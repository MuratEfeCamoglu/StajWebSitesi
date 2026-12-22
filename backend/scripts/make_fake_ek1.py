"""Sahte EK-1 veri seti üretir (gerçek kişi/firma yok).

Her durum için:
  <ad>.pdf               — çizilmiş form (PyMuPDF, vektör yazı/imza; bazı durumlarda yapıştırılmış PNG)
  <ad>.extraction.json   — "kusursuz okuyucu" çıktısı (FakeExtractor bunu döndürür)
ve klasöre labels.json   — her belge için 25 maddenin beklenen kararı (komisyon etiketi yerine).

Kullanım:  uv run python scripts/make_fake_ek1.py [hedef_klasör]   (varsayılan: data/fake_ek1)
"""

from __future__ import annotations

import hashlib
import json
import math
import random
import sys
from dataclasses import asdict, dataclass, field, replace
from datetime import date
from pathlib import Path

import pymupdf

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.ai.model_rules import FORM_VERSIONS  # noqa: E402
from app.ai.pdf import render_pages  # noqa: E402
from app.ai.schema import EK1Extraction  # noqa: E402
from app.audit import AuditContext, EK1Fields, evaluate_all  # noqa: E402

UPLOAD_DATE = date(2026, 12, 22)
A4 = pymupdf.paper_rect("a4")
INK = (0.12, 0.2, 0.65)       # mavi tükenmez
STAMP = (0.45, 0.2, 0.6)      # mor ıstampa
FONT = pymupdf.Font("notos")
BOLD = pymupdf.Font("notosbo")

BASE = EK1Fields(
    ogrenci_no="202313709045", ad_soyad="Ayşe Yılmaz", tc_kimlik="12345678950", uyruk="T.C.",
    ogrenci_eposta="ayse@ornek.com", ogrenci_telefon="0532 123 45 67",
    firma_adi="Örnek Yazılım A.Ş.", faaliyet_alani="Yazılım geliştirme",
    firma_telefon="0216 234 34 10", firma_eposta="info@ornekyazilim.com",
    calisan_sayisi="50", muhendis_sayisi="10 Bilgisayar", yurt_disi="H",
    baslama_tarihi="02.08.2027", bitis_tarihi="27.08.2027", cumartesi="H", ucret="E", staj_gun_sayisi="20",
    yetkili_ad_soyad="Hüseyin Güneş", yetkili_unvan="Genel Müdür",
    yetkili_eposta="huseyin@ornekyazilim.com", yetkili_telefon="0216 234 34 10",
    yetkili_kase_metni="ÖRNEK YAZILIM A.Ş.", ogrenci_onay_tarihi="21.12.2026",
)


@dataclass
class Case:
    name: str
    about: str
    fields: EK1Fields = field(default_factory=lambda: BASE)
    ek: str = "EK-1"                       # "EK-1A" → madde 0 yanlış
    header: dict = field(default_factory=lambda: dict(FORM_VERSIONS["güncel sürüm"]))
    kase: str = "islak"                    # islak | yapistirilmis | yok
    yetkili_imza: str = "islak"            # islak | yapistirilmis | seffaf_png | yok
    ogrenci_imza: str = "islak"
    scanned: bool = False
    # Modelin (kusursuz okuyucunun) kararları ve etiketler için elle verilenler:
    model: dict = field(default_factory=dict)
    labels: dict = field(default_factory=dict)


CASES = [
    Case("01_gecerli_ilk_surum", "Her şey doğru, formun ilk sürümü.",
         header=dict(FORM_VERSIONS["ilk sürüm"])),
    Case("02_gecerli_guncel_surum", "Her şey doğru, formun güncel sürümü."),
    Case("03_ek1a_donem_ici", "Yanlış form: EK-1A dönem içi.", ek="EK-1A",
         model={0: ("yanlış", "Sağ üstte EK-1A ve başlıkta Dönem İçi yazıyor.")}),
    Case("04_baslik_karisik", "Başlık kutusu iki sürümün karışımı.",
         header={**FORM_VERSIONS["ilk sürüm"], "revizyon_tarihi": "08.07.2026"},
         model={25: ("yanlış", "Revizyon tarihi 08.07.2026 ama revizyon no 00.")}),
    Case("05_firma_telefon_yok", "Firma telefonu boş.", fields=replace(BASE, firma_telefon=None)),
    Case("06_muhendis_yalniz_sayi", "Mühendis alanı yalnız sayı.", fields=replace(BASE, muhendis_sayisi="18"),
         model={10: ("yanlış", "Yalnızca '18' yazıyor, mühendislik alanı yok.")}),
    Case("07_calisan_yaziyla", "Çalışan sayısı yazıyla.", fields=replace(BASE, calisan_sayisi="elli"),
         model={9: ("doğru", "'elli' yazıyor, sıfırdan büyük.")}),
    Case("08_kase_yapistirilmis", "Kaşe düz zeminli PNG olarak yapıştırılmış.", kase="yapistirilmis"),
    Case("09_imza_seffaf_png", "Yetkili imzası saydam PNG: göze ıslak görünür, PDF'te ayrı resim.",
         yetkili_imza="seffaf_png", labels={20: "yanlış"}),
    Case("10_ogrenci_imza_yok", "Öğrenci imzalamamış.", ogrenci_imza="yok"),
    Case("11_yetkili_imza_yok", "Kaşe var, yetkili imzası yok.", yetkili_imza="yok"),
    Case("12_gun_sayisi_25", "Gün sayısı tarihlerle uyuşmuyor.", fields=replace(BASE, staj_gun_sayisi="25")),
    Case("13_taranmis", "Kâğıt form taranmış (tek sayfa resmi).", scanned=True),
]


# --- Çizim --------------------------------------------------------------------

def text(page, x, y, s, size=9.0, bold=False, color=(0, 0, 0)):
    page.insert_text((x, y), s, fontsize=size, fontname="nb" if bold else "nr", color=color)


def wet_signature(page, rect: pymupdf.Rect, seed: int):
    """Vektör eğrilerle ıslak imza taklidi: kalınlığı değişen, yazıların üstüne binen çizgiler."""
    rnd = random.Random(seed)
    x, y = rect.x0 + 8, rect.y0 + rect.height * 0.6
    for _ in range(6):
        p0 = pymupdf.Point(x, y)
        x += rnd.uniform(10, 22)
        p3 = pymupdf.Point(x, y + rnd.uniform(-6, 6))
        c1 = pymupdf.Point(p0.x + 4, p0.y - rnd.uniform(8, 16))
        c2 = pymupdf.Point(p3.x - 4, p3.y + rnd.uniform(4, 14))
        page.draw_bezier(p0, c1, c2, p3, color=INK, width=rnd.uniform(0.6, 1.6))
        y = p3.y
    page.draw_line((rect.x0 + 6, y + 6), (x + 6, y + 2), color=INK, width=0.7)


def wet_stamp(page, rect: pymupdf.Rect, label: str):
    c = pymupdf.Point(rect.x0 + rect.width * 0.62, rect.y0 + rect.height * 0.5)
    page.draw_circle(c, 31, color=STAMP, width=1.4)
    page.draw_circle(c, 27, color=STAMP, width=0.6)
    w = FONT.text_length(label, 5)
    page.insert_text((c.x - w / 2, c.y + 2), label, fontsize=5, fontname="nr", color=STAMP,
                     morph=(c, pymupdf.Matrix(-8)))


def png_of(draw, w=150, h=70, bg=(0.93, 0.93, 0.9), transparent=False) -> bytes:
    """Ayrı bir sayfada çizip PNG'ye çevirir (yapıştırılmış imza/kaşe görüntüsü)."""
    doc = pymupdf.open()
    p = doc.new_page(width=w, height=h)
    p.insert_font(fontname="nr", fontbuffer=FONT.buffer)
    if not transparent:
        p.draw_rect(p.rect, color=None, fill=bg)
    draw(p, pymupdf.Rect(0, 0, w, h))
    pix = p.get_pixmap(dpi=96, alpha=transparent)
    return pix.tobytes("png")


def place_mark(page, rect: pymupdf.Rect, kind: str, mode: str, seed: int, label: str = "") -> pymupdf.Rect | None:
    """kind: imza | kase; mode: islak | yapistirilmis | seffaf_png | yok. İşaretin kapladığı alanı döndürür."""
    if mode == "yok":
        return None
    if kind == "imza":
        def drawer(p, r):
            return wet_signature(p, r, seed)
        mid = rect.y0 + rect.height * 0.6
        wet_area = pymupdf.Rect(rect.x0 + 4, mid - 24, rect.x0 + 160, mid + 18) & rect
        target = pymupdf.Rect(rect.x0 + 4, rect.y0 + 4, rect.x0 + 114, rect.y0 + 54)
    else:
        def drawer(p, r):
            return wet_stamp(p, r, label)
        cx, cy = rect.x0 + rect.width * 0.62, rect.y0 + rect.height * 0.5
        wet_area = pymupdf.Rect(cx - 33, cy - 33, cx + 33, cy + 33)
        target = pymupdf.Rect(rect.x1 - 80, rect.y0 + 2, rect.x1 - 2, rect.y0 + 56)
    if mode == "islak":
        drawer(page, rect)
        return wet_area
    page.insert_image(target, stream=png_of(drawer, transparent=(mode == "seffaf_png")))
    return target


ROWS_STUDENT = [("Öğrenci No", "ogrenci_no"), ("Adı Soyadı", "ad_soyad"), ("T.C. Kimlik No", "tc_kimlik"),
                ("Uyruğu", "uyruk"), ("E-posta", "ogrenci_eposta"), ("Telefon", "ogrenci_telefon")]
ROWS_FIRM = [("Firma Adı", "firma_adi"), ("Faaliyet Alanı", "faaliyet_alani"), ("Telefon", "firma_telefon"),
             ("E-posta", "firma_eposta"), ("Çalışan Sayısı", "calisan_sayisi"),
             ("Mühendis Sayısı ve Alanları", "muhendis_sayisi"), ("Yurt dışı mı? (E/H)", "yurt_disi"),
             ("Staja Başlama Tarihi", "baslama_tarihi"), ("Staj Bitiş Tarihi", "bitis_tarihi"),
             ("Cumartesi çalışılacak mı? (E/H)", "cumartesi"), ("Ücret ödenecek mi? (E/H)", "ucret"),
             ("Yapacağı Staj Türü ve Gün Sayısı", "staj_gun_sayisi")]
ROWS_BOSS = [("Adı Soyadı", "yetkili_ad_soyad"), ("Unvanı", "yetkili_unvan"), ("E-posta", "yetkili_eposta"),
             ("Telefon", "yetkili_telefon")]
HEADER_ROWS = [("Doküman No", "dokuman_no"), ("İlk Yayın Tarihi", "ilk_yayin_tarihi"),
               ("Revizyon Tarihi", "revizyon_tarihi"), ("Revizyon No", "revizyon_no"), ("Sayfa No", "sayfa_no")]


def draw_form(case: Case) -> tuple[bytes, dict[str, pymupdf.Rect]]:
    doc = pymupdf.open()
    page = doc.new_page(width=A4.width, height=A4.height)
    page.insert_font(fontname="nr", fontbuffer=FONT.buffer)
    page.insert_font(fontname="nb", fontbuffer=BOLD.buffer)
    f = case.fields

    # Sağ üst: EK etiketi ve başlık kutusu
    text(page, 520, 30, case.ek, 11, bold=True)
    hx, hy = 400, 38
    for i, (label, key) in enumerate(HEADER_ROWS):
        r = pymupdf.Rect(hx, hy + i * 13, hx + 160, hy + (i + 1) * 13)
        page.draw_rect(r, color=(0, 0, 0), width=0.5)
        page.draw_line((hx + 78, r.y0), (hx + 78, r.y1), color=(0, 0, 0), width=0.5)
        text(page, hx + 3, r.y1 - 3.5, label, 7)
        text(page, hx + 82, r.y1 - 3.5, case.header.get(key) or "", 7)
    text(page, 40, 60, "ÖRNEK ÜNİVERSİTESİ MÜHENDİSLİK FAKÜLTESİ", 10, bold=True)
    title = "ZORUNLU STAJ KABUL FORMU (Yaz stajı)" if case.ek == "EK-1" else "ZORUNLU STAJ KABUL FORMU (Dönem İçi)"
    text(page, 150, 125, title, 13, bold=True)

    y = 150

    def section(name, rows):
        nonlocal y
        text(page, 40, y, name, 10, bold=True)
        y += 6
        for label, key in rows:
            r = pymupdf.Rect(40, y, 555, y + 17)
            page.draw_rect(r, color=(0, 0, 0), width=0.4)
            page.draw_line((230, r.y0), (230, r.y1), color=(0, 0, 0), width=0.4)
            text(page, 44, r.y1 - 5, label, 8)
            value = getattr(f, key)
            if value:
                text(page, 236, r.y1 - 5, value, 9, color=INK)  # elle doldurulmuş gibi mavi
            y += 17
        y += 14

    section("Öğrencinin", ROWS_STUDENT)
    section("Staj yapılan yerin", ROWS_FIRM)
    boss_top = y
    section("İşveren veya yetkilinin", ROWS_BOSS)

    boxes = {}
    sign = pymupdf.Rect(40, y, 300, y + 75)
    page.draw_rect(sign, color=(0, 0, 0), width=0.6)
    text(page, 44, sign.y0 + 10, "İmza/Kaşe", 8, bold=True)
    boxes["imza_kase_kutusu"] = sign
    boxes["kase"] = place_mark(page, sign, "kase", case.kase, 1, f.yetkili_kase_metni or "")
    boxes["yetkili_imza"] = place_mark(page, sign, "imza", case.yetkili_imza, sum(map(ord, case.name)))

    onay = pymupdf.Rect(320, y, 555, y + 75)
    page.draw_rect(onay, color=(0, 0, 0), width=0.6)
    text(page, 324, onay.y0 + 10, "Öğrencinin Onayı", 8, bold=True)
    text(page, 324, onay.y0 + 22, "Bilgilerin doğruluğunu onaylarım.", 7)
    text(page, 324, onay.y1 - 6, "Tarih:", 8)
    if f.ogrenci_onay_tarihi:
        text(page, 352, onay.y1 - 6, f.ogrenci_onay_tarihi, 8, color=INK)
    boxes["ogrenci_onay_kutusu"] = onay
    boxes["ogrenci_imza"] = place_mark(page, pymupdf.Rect(onay.x0 + 90, onay.y0 + 20, onay.x1, onay.y1), "imza",
                                       case.ogrenci_imza, 7)
    assert boss_top < y

    doc.subset_fonts()
    doc.set_metadata({})
    pdf = doc.tobytes(garbage=3, deflate=True, no_new_id=True)
    if case.scanned:  # tarama: sayfanın tamamı tek resim
        scan = pymupdf.open()
        sp = scan.new_page(width=A4.width, height=A4.height)
        pix = pymupdf.open(stream=pdf, filetype="pdf")[0].get_pixmap(dpi=150, colorspace=pymupdf.csGRAY)
        sp.insert_image(sp.rect, stream=pix.tobytes("png"))
        scan.set_metadata({})
        pdf = scan.tobytes(garbage=3, deflate=True, no_new_id=True)
    return pdf, boxes


# --- Etiket ve kusursuz okuyucu çıktısı ---------------------------------------

def mark_answer(mode: str, what: str, area: dict | None) -> dict:
    if mode == "yok":
        return {"var": False, "islak": "belirsiz", "resim_gibi_yapistirilmis": "belirsiz",
                "gerekce": f"{what} kutuda yok.", "konum": None}
    if mode == "yapistirilmis":
        return {"var": True, "islak": "hayır", "resim_gibi_yapistirilmis": "evet",
                "gerekce": f"{what} gri düz zeminli dikdörtgen içinde, kenarları keskin.", "konum": area}
    # islak ya da saydam PNG (göze ıslak görünür)
    return {"var": True, "islak": "evet", "resim_gibi_yapistirilmis": "hayır",
            "gerekce": f"{what} mürekkep izi gibi, çizgi kalınlığı değişiyor.", "konum": area}


def to_pixels(r: pymupdf.Rect | None, scale: float) -> dict | None:
    if r is None:
        return None
    return {"sayfa": 1, "x0": math.floor(r.x0 * scale), "y0": math.floor(r.y0 * scale),
            "x1": math.ceil(r.x1 * scale), "y1": math.ceil(r.y1 * scale)}


def build(case: Case, out: Path) -> dict:
    pdf, boxes = draw_form(case)
    sha = hashlib.sha256(pdf).hexdigest()
    scale = render_pages(pdf, max_pages=1)[0].scale

    def decision(no, default):
        k, g = case.model.get(no, ("doğru", default))
        return {"karar": k, "gerekce": g}

    ex = EK1Extraction.model_validate({
        "alanlar": asdict(case.fields),
        "kural_0_belge_turu": decision(0, "Sağ üstte EK-1, başlıkta Zorunlu Staj Kabul Formu (Yaz stajı)."),
        "kural_9_calisan_sayisi": decision(9, f"Çalışan sayısı {case.fields.calisan_sayisi}."),
        "kural_10_muhendis_sayisi": decision(10, f"Mühendis: {case.fields.muhendis_sayisi}."),
        "kural_25_baslik_kutusu": decision(25, "Başlık kutusu sürümle aynı."),
        "baslik_kutusu": case.header,
        "yetkili_kase": mark_answer(case.kase, "Kaşe", to_pixels(boxes["kase"], scale)),
        "yetkili_imza": mark_answer(case.yetkili_imza, "Yetkili imzası", to_pixels(boxes["yetkili_imza"], scale)),
        "ogrenci_imza": mark_answer(case.ogrenci_imza, "Öğrenci imzası", to_pixels(boxes["ogrenci_imza"], scale)),
        "imza_kase_kutusu": to_pixels(boxes["imza_kase_kutusu"], scale),
        "ogrenci_onay_kutusu": to_pixels(boxes["ogrenci_onay_kutusu"], scale),
    })

    # Etiketler: kod kuralları gerçek alanlardan hesaplanır, model maddeleri durumdan.
    labels = {r.rule_no: r.verdict.value for r in evaluate_all(case.fields, AuditContext(upload_date=UPLOAD_DATE))}
    labels[0] = "yanlış" if case.ek != "EK-1" else "doğru"
    labels[9] = case.model.get(9, ("doğru",))[0]
    labels[10] = case.model.get(10, ("doğru",))[0]
    labels[25] = "doğru" if case.header in FORM_VERSIONS.values() else "yanlış"
    labels[19] = "doğru" if case.kase == "islak" else "yanlış"
    labels[20] = "doğru" if case.yetkili_imza == "islak" else "yanlış"
    labels[22] = "doğru" if case.ogrenci_imza == "islak" else "yanlış"
    labels.update(case.labels)

    (out / f"{case.name}.pdf").write_bytes(pdf)
    (out / f"{case.name}.extraction.json").write_text(json.dumps(
        {"pdf_sha256": sha, "extraction": ex.model_dump(mode="json")}, ensure_ascii=False, indent=1),
        encoding="utf-8")
    return {"aciklama": case.about, "labels": {str(k): labels[k] for k in sorted(labels)}}


def main() -> None:
    out = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parent.parent / "data" / "fake_ek1"
    out.mkdir(parents=True, exist_ok=True)
    meta = {"yukleme_tarihi": UPLOAD_DATE.isoformat(), "belgeler": {}}
    for case in CASES:
        meta["belgeler"][f"{case.name}.pdf"] = build(case, out)
    (out / "labels.json").write_text(json.dumps(meta, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"{len(CASES)} sahte EK-1: {out}")


if __name__ == "__main__":
    main()
