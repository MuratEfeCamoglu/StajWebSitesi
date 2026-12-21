# Dijital Staj Otomasyonu (ders projesi)

İleri İnternet Programı ders projesi. Resmî kullanım yok, yalnız sahte verilerle çalışır.
Plan ve adımlar: [docs/PLAN.md](docs/PLAN.md)

## Durum
- [x] Adım 1 — EK-1 kural motoru (kodla karar verilen 18 madde)
- [x] Adım 2 — Backend iskeleti (FastAPI + SQLite)

## Çalıştırma
```bash
cd backend && uv sync
```
```bash
cd backend && uv run python -m app.seed
```
```bash
cd backend && uv run uvicorn app.main:app --reload
```
Swagger: http://127.0.0.1:8000/docs — demo kullanıcıları: `komisyon@ornek.edu.tr` / `danisman@ornek.edu.tr`, parola `demo1234`.

Demo akışı (Swagger'da sağ üstten **Authorize** ile token girilir):
1. `POST /auth/register` (öğrenci, `kvkk_onay: true`) → token
2. `POST /applications` → `TASLAK`
3. `POST /applications/{id}/documents` (`doc_type=EK1`, PDF) → `YUKLENDI`
4. Komisyon `POST /auth/login` → `POST /applications/{id}/audit/manual` (EK-1 alanları JSON) → `ON_DENETIM_UYGUN` / `ON_DENETIM_HATALI`
5. `GET /applications/{id}` → belgeler, durum geçmişi, son denetim

## Testler
```bash
cd backend && uv run pytest -q
```

## Yapı
```
backend/app/audit/
  validators.py   ortak tanımlar (tarih, telefon, e-posta, TC, öğrenci no, ad soyad, E/H)
  calendar.py     akademik takvim, yaz stajı dönemi, bayramlar
  workdays.py     iş günü hesabı (kural 26)
  rules.py        kurallar 1–8, 11–18, 21, 26 → evaluate_all()
backend/app/
  main.py         FastAPI uygulaması
  models.py       SQLite tabloları (kullanıcı, başvuru, belge, durum geçmişi, denetim)
  auth.py         parola + bearer token, rol kontrolü
  workflow.py     başvuru durum makinesi
  routers/        /auth, /applications uçları
  seed.py         demo kullanıcıları
backend/tests/    dokümandaki örneklerle testler
```
