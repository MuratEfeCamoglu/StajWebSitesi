# Dijital Staj Otomasyonu (ders projesi)

İleri İnternet Programı ders projesi. Resmî kullanım yok, yalnız sahte verilerle çalışır.
Plan ve adımlar: [docs/PLAN.md](docs/PLAN.md)

## Durum
- [x] Adım 1 — EK-1 kural motoru (kodla karar verilen 18 madde)
- [x] Adım 2 — Backend iskeleti (FastAPI + SQLite)
- [x] Adım 3 — YZ ön denetimi (VLM + PDF incelemesi, 25 madde)
- [x] Adım 4 — Öğrenci arayüzü (Next.js)
- [x] Adım 5 — Komisyon paneli + staj bürosu
- [x] Adım 6 — Bildirimler (e-posta / Telegram)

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
4. EK-1 yüklenince YZ ön denetimi arka planda çalışır → `ON_DENETIM_UYGUN` / `ON_DENETIM_HATALI`
   (YZ hata verirse durum `YUKLENDI` kalır, geçmişe "YZ ön denetimi yapılamadı" notu düşer).
5. Komisyon `POST /auth/login` → `POST /applications/{id}/audit/ai` (yeniden çalıştır) ya da
   `POST /applications/{id}/audit/manual` (alanları elle gir)
6. `GET /applications/{id}` → belgeler, durum geçmişi, son denetim (25 madde + gerekçe)

## YZ ön denetimi (Adım 3)
Gerçek model (Claude API) için kimlik bilgisi:
```bash
ant auth login   # or set ANTHROPIC_API_KEY
```
API çağrısı yapmadan denemek için sahte sağlayıcı (hazır çıktılar, sahte PDF seti):
```bash
cd backend && uv run python scripts/make_fake_ek1.py
```
```bash
cd backend && STAJ_LLM_PROVIDER=fake STAJ_FAKE_DIR=data/fake_ek1 uv run uvicorn app.main:app --reload
```
Sonra `data/fake_ek1/*.pdf` dosyalarından birini EK-1 olarak yükle.

Doğruluk raporu (madde madde isabet; `--provider claude` gerçek API çağrısı yapar, ücretlidir):
```bash
cd backend && uv run python scripts/accuracy_report.py data/fake_ek1 --provider fake
```

| Ortam değişkeni | Varsayılan | Anlamı |
|---|---|---|
| `STAJ_LLM_PROVIDER` | `claude` | `claude` ya da `fake` |
| `STAJ_FAKE_DIR` | — | sahte sağlayıcının `*.extraction.json` klasörü |
| `STAJ_AI_AUTO` | `1` | `0`: yüklemede otomatik denetim yok |
| `STAJ_LLM_MODEL` / `STAJ_LLM_EFFORT` | `claude-opus-5-5` / `high` | model ve düşünme düzeyi |

Model reddederse istek sunucu tarafında yedek modele yönlendirilir (server-side fallback açık).
Islak imza/kaşe maddelerinde (19, 20, 22) model ile PDF incelemesi çelişirse karar `belirsiz` olur, komisyon bakar.

## Öğrenci arayüzü (Adım 4)
Backend açıkken (`STAJ_LLM_PROVIDER=fake STAJ_FAKE_DIR=data/fake_ek1` ile anahtarsız çalışır):
```bash
cd frontend && npm install
```
```bash
cd frontend && npm run dev
```
http://localhost:3000 — kayıt (KVKK onayı zorunlu, öğrenci no `YYYY13709NNN`) → başvuru (dönem, ücretli mi)
→ belge yükleme (ücretsiz: EK-1; ücretli: EK-1 + EK-2 + Excel) → ön denetim sonucu otomatik gelir
→ hatalı / komisyonun bakacağı maddeler, gerekçeleriyle → 19, 20, 22 için "imzam ıslak" itirazı → süreç geçmişi.

Backend adresi farklıysa `frontend/.env.local` içine `NEXT_PUBLIC_API_URL=...` (örnek: `frontend/.env.example`).
Backend izinli kökenler: `STAJ_CORS_ORIGINS` (varsayılan `http://localhost:3000,http://127.0.0.1:3000`).

Not: sahte EK-1'ler 2026 yaz stajı için hazırlandı; bugünün tarihiyle yüklenince 21. madde (zamanında teslim) hatalı çıkabilir.

## Komisyon paneli + staj bürosu (Adım 5)
Demo kullanıcısı: `cd backend && uv run python -m app.seed` → `komisyon@ornek.edu.tr` / `demo1234`.

- **Başvurular** (`/komisyon`): sekmeler (karar bekleyen / büroya gönderilecek / büroda / okul onayı verildi), öğrenci, hatalı-belirsiz madde ve itiraz sayısı.
- **Detay** (`/komisyon/{id}`): solda PDF, sağda kural sonuçları + itirazlar + YZ'yi yeniden çalıştır.
  Karar: **Onayla** (zorunlu belgeler tamsa) ya da **Düzeltme iste** (not zorunlu, öğrenci görür).
  Onaydan sonra öğrenci belge değiştiremez; komisyon onayı geri alıp düzeltme isteyebilir.
- **Ayarlar**: staj bürosu e-posta adresi.
- **Toplu gönderim**: "Büroya gönderilecek" sekmesinde seç → tek Excel (öğrenci no, ad, TC, firma, tarihler, gün sayısı)
  → büroya e-posta → durum `Staj bürosunda`. Geçmiş + Excel indirme: **Büro gönderimleri**.
- **Onay belgesi**: büro imzalı belgeyi komisyon yükler → `Okul onayı verildi`; öğrenci belgeyi açar,
  e-Devlet'ten sigorta girişini kontrol etmesi hatırlatılır.

E-posta: `STAJ_SMTP_HOST` yoksa ileti gönderilmez, `storage/outbox/*.eml` olarak kaydedilir (demo için yeterli).
Gerçek gönderim için (kimlik bilgileri yalnız ortam değişkeninden):

| Değişken | Varsayılan | |
|---|---|---|
| `STAJ_SMTP_HOST` / `STAJ_SMTP_PORT` | — / `587` | SMTP sunucusu |
| `STAJ_SMTP_USER` / `STAJ_SMTP_PASSWORD` | — | SMTP girişi |
| `STAJ_SMTP_STARTTLS` | `1` | `0`: STARTTLS kapalı |
| `STAJ_MAIL_FROM` | `staj-otomasyonu@localhost` | gönderen adresi |

## Bildirimler (Adım 6)
Öğrenci **Bildirimler** sayfasında (`/basvurular/bildirimler`) kanal seçer: e-posta (kayıt adresi) ya da Telegram.
Telegram için: botu açıp `/start` yazar, `@userinfobot`'tan aldığı Id'yi sohbet kimliği olarak girer → **Deneme mesajı gönder**.

Durum değişince giden mesajlar (rapordaki metinler):

| Durum | Mesaj |
|---|---|
| Ön denetim uygun | evrak ön denetimden geçti, komisyon kararı bekleniyor |
| Ön denetim hatalı | "eksiklikler tespit edilmiştir…" + hatalı maddeler ve nedenleri |
| Düzeltme istendi | "eksiklikler tespit edilmiştir, evrakı tekrar yükleyiniz" + komisyon notu |
| Onaylandı | "staj evraklarınız doğru olarak onaylanmıştır" |
| Staj bürosunda / Okul onayı verildi | büroya gönderildi / onay belgesi hazır, e-Devlet kontrolü |

Gönderim işlem kaydedildikten sonra arka planda yapılır; sonuç (`smtp`, `telegram`, `dosya`, `hata`) listede görünür.
Bot token'ı yoksa Telegram mesajı `storage/outbox/telegram/*.txt` olarak yazılır (demo için yeterli).

| Değişken | Varsayılan | |
|---|---|---|
| `STAJ_TELEGRAM_BOT_TOKEN` | — | @BotFather'dan alınan token (yalnız ortam değişkeni; loglara/hata mesajlarına yazılmaz) |
| `STAJ_TELEGRAM_API_URL` | `https://api.telegram.org` | testte yerel sahte sunucu |
| `STAJ_NOTIFY_SYNC` | `0` | `1`: gönderimi istek içinde yap (testler) |

## Testler
```bash
cd backend && uv run pytest -q
```
```bash
cd frontend && npm run lint && npm run build
```

## Yapı
```
backend/app/audit/
  validators.py   ortak tanımlar (tarih, telefon, e-posta, TC, öğrenci no, ad soyad, E/H)
  calendar.py     akademik takvim, yaz stajı dönemi, bayramlar
  workdays.py     iş günü hesabı (kural 26)
  rules.py        kurallar 1–8, 11–18, 21, 26 → evaluate_all()
backend/app/ai/
  schema.py       modelin döndürdüğü JSON şeması (alanlar + madde kararları + kutu konumları)
  pdf.py          sayfa görüntüsü üretme, gömülü resim bulma (PyMuPDF)
  extractor.py    Claude / sahte sağlayıcı
  model_rules.py  maddeler 0, 9, 10, 19, 20, 22, 25
  pipeline.py     PDF → 25 madde
backend/scripts/  sahte EK-1 üretici, doğruluk raporu
backend/data/fake_ek1/  13 sahte EK-1 + etiketler
backend/app/
  main.py         FastAPI uygulaması
  models.py       SQLite tabloları (kullanıcı, başvuru, belge, durum geçmişi, denetim)
  auth.py         parola + bearer token, rol kontrolü
  office.py       büro Excel'i + e-posta (SMTP ya da outbox)
  notify.py       durum → mesaj şablonu, e-posta / Telegram gönderimi
  workflow.py     başvuru durum makinesi
  routers/        /auth, /applications (+ karar, onay belgesi), /settings, /batches, /notifications
  seed.py         demo kullanıcıları
backend/tests/    dokümandaki örneklerle testler
frontend/src/
  lib/api.ts          backend istemcisi (token localStorage'da)
  lib/labels.ts       durum / belge / karar etiketleri
  components/Shell.tsx  oturum + rol kontrolü, üst çubuk
  app/giris/          giriş + öğrenci kaydı (KVKK)
  app/basvurular/     başvuru listesi, yeni başvuru, detay (belgeler, denetim, itiraz, geçmiş)
  app/basvurular/bildirimler/  kanal seçimi (e-posta / Telegram), deneme mesajı, gelen bildirimler
  app/komisyon/       liste + toplu gönderim, detay (PDF + kurallar + karar), ayarlar, gönderimler
```
