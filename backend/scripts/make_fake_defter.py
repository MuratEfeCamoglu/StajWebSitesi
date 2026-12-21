"""Sahte staj defterleri + sicil fişi üretir (Adım 7 demosu ve testleri için).

    uv run python scripts/make_fake_defter.py          # → data/fake_defter/

- defter_temiz.pdf      6 sayfa, her gün bir iş
- defter_sorunlu.pdf    6 sayfa: 3. sayfa boş, 5. sayfa 4. sayfanın tekrarı
- defter_duzeltme.pdf   sorunlu defterin 3. ve 5. sayfaları için düzeltilmiş 2 sayfa
- sicil_fisi.pdf        mühürlü sicil fişi taraması yerine geçen tek sayfa
Hepsi uydurma; gerçek kişi/firma yok.
"""

from __future__ import annotations

from pathlib import Path

import pymupdf

OUT = Path(__file__).resolve().parent.parent / "data" / "fake_defter"
FONT = pymupdf.Font("notos")
BOLD = pymupdf.Font("notosbo")
FIRMA = "Örnek Yazılım Teknolojileri A.Ş."

DAYS = [
    ("1. gün — 06.07.2026", "Firmaya giriş yaptım, iş güvenliği eğitimi aldım. Ekip lideri projeleri ve "
     "kullanılan teknolojileri (Python, FastAPI, PostgreSQL, Git) tanıttı. Geliştirme ortamımı kurdum."),
    ("2. gün — 07.07.2026", "Şirketin stok takip uygulamasının kod yapısını inceledim. Katmanlı mimari, "
     "servis ve depo sınıfları üzerine notlar aldım; birim testlerini yerelde çalıştırdım."),
    ("3. gün — 08.07.2026", "Ürün listeleme ucuna sayfalama ekleme görevi aldım. Sorgu parametrelerini "
     "doğrulayan şemayı yazdım, iki yeni birim testi ekledim ve kod incelemesine gönderdim."),
    ("4. gün — 09.07.2026", "Kod incelemesindeki yorumları düzelttim. Veritabanı sorgusunun yavaş olduğunu "
     "fark edip ürün adı sütununa indeks önerdim; EXPLAIN çıktısıyla farkı ölçtüm."),
    ("5. gün — 10.07.2026", "Hata kayıtlarını toplayan servisin Docker ile çalıştırılmasını öğrendim. "
     "docker compose dosyasına sağlık kontrolü ekledim ve ekip toplantısında sundum."),
    ("6. gün — 13.07.2026", "Haftalık değerlendirme yaptık. Yaptığım değişiklikler ana dala alındı. "
     "Sonraki hafta için raporlama ekranındaki Excel dışa aktarma görevini planladık."),
]


def new_doc() -> pymupdf.Document:
    return pymupdf.open()


def page(doc: pymupdf.Document, title: str | None, body: str | None, no: int | None = None) -> None:
    p = doc.new_page(width=595, height=842)
    p.insert_font(fontname="nr", fontbuffer=FONT.buffer)
    p.insert_font(fontname="nb", fontbuffer=BOLD.buffer)
    if title is None:  # boş sayfa (yalnız çizgiler, metin yok)
        for y in range(120, 780, 28):
            p.draw_line((60, y), (535, y), color=(0.85, 0.85, 0.9), width=0.5)
        return
    p.insert_text((60, 60), "STAJ DEFTERİ", fontsize=9, fontname="nb", color=(0.3, 0.3, 0.3))
    p.insert_text((400, 60), FIRMA, fontsize=7, fontname="nr", color=(0.3, 0.3, 0.3))
    p.insert_text((60, 100), title, fontsize=13, fontname="nb")
    p.insert_textbox(pymupdf.Rect(60, 120, 535, 600), body, fontsize=11, fontname="nr", lineheight=1.5)
    p.insert_text((60, 760), "Kontrol eden yetkili: Deniz Örnek   İmza: ________", fontsize=9, fontname="nr")
    if no is not None:
        p.insert_text((290, 810), str(no), fontsize=9, fontname="nr")


def save(doc: pymupdf.Document, name: str) -> None:
    doc.subset_fonts()
    doc.save(OUT / name, garbage=3, deflate=True)
    doc.close()
    print(f"+ {OUT / name}")


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)

    d = new_doc()
    for i, (t, b) in enumerate(DAYS, 1):
        page(d, t, b, i)
    save(d, "defter_temiz.pdf")

    d = new_doc()
    for i, (t, b) in enumerate(DAYS, 1):
        if i == 3:
            page(d, None, None)
        elif i == 5:
            page(d, *DAYS[3], 4)  # 4. sayfanın tekrarı
        else:
            page(d, t, b, i)
    save(d, "defter_sorunlu.pdf")

    d = new_doc()
    page(d, *DAYS[2], 3)
    page(d, *DAYS[4], 5)
    save(d, "defter_duzeltme.pdf")

    d = new_doc()
    p = d.new_page(width=595, height=842)
    p.insert_font(fontname="nr", fontbuffer=FONT.buffer)
    p.insert_font(fontname="nb", fontbuffer=BOLD.buffer)
    p.insert_text((150, 80), "ÖĞRENCİ STAJ SİCİL FİŞİ (SAHTE ÖRNEK)", fontsize=13, fontname="nb")
    lines = [f"Staj yeri: {FIRMA}", "Staj tarihleri: 06.07.2026 – 14.08.2026",
             "Devam durumu: Tam", "Genel değerlendirme: Çok iyi",
             "Yetkili: Deniz Örnek, Yazılım Ekip Lideri"]
    for k, line in enumerate(lines):
        p.insert_text((70, 140 + 28 * k), line, fontsize=11, fontname="nr")
    p.draw_circle((450, 700), 45, color=(0.2, 0.3, 0.7), width=2)
    p.insert_text((418, 704), "ÖRNEK MÜHÜR", fontsize=8, fontname="nb", color=(0.2, 0.3, 0.7))
    save(d, "sicil_fisi.pdf")


if __name__ == "__main__":
    main()
