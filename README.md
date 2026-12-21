# Dijital Staj Otomasyonu (ders projesi)

İleri İnternet Programı ders projesi. Resmî kullanım yok, yalnız sahte verilerle çalışır.
Plan ve adımlar: [docs/PLAN.md](docs/PLAN.md)

## Durum
- [x] Adım 1 — EK-1 kural motoru (kodla karar verilen 18 madde)

## Testleri çalıştırma
```bash
cd backend && uv run --with pytest pytest -q
```

## Yapı
```
backend/app/audit/
  validators.py   ortak tanımlar (tarih, telefon, e-posta, TC, öğrenci no, ad soyad, E/H)
  calendar.py     akademik takvim, yaz stajı dönemi, bayramlar
  workdays.py     iş günü hesabı (kural 26)
  rules.py        kurallar 1–8, 11–18, 21, 26 → evaluate_all()
backend/tests/    dokümandaki örneklerle testler
```
