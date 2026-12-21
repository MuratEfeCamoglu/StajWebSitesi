# Dijital Staj Otomasyonu — Proje Planı

Kaynaklar: ders ses kaydı raporu (NotebookLM, 21.12.2026), `EK-1 Denetim Kuralları` (KDYS.FR.0296, sürüm 1, 25 kural).

---

## 1. Kapsam Özeti

- Ölçek: ~400 öğrenci, yılda 200–300 başvuru, ~200 defter × ~20 sayfa = ~4.000 sayfa.
- Hedef: başvurudan OBS not girişine kadar uçtan uca tek sistem. Bölüm → fakülte → üniversite → ülke ölçeğine genişleyebilir (çok birimli yapı).
- Süre: 2–3 hafta, çalışan YZ entegrasyonu dahil.
- KVKK: prototipte bulut LLM + **sahte evrak**; üretimde yerel model (veri kurum dışına çıkmaz).

## 2. Aktörler / Roller

| Rol | Yetki |
|---|---|
| Öğrenci | Başvuru, belge yükleme, itiraz ("imzam var"), defter yükleme, chatbot, bildirim tercihi |
| Komisyon başkanı / üyesi (admin) | Başvuru onay/ret, toplu staj bürosu gönderimi, defter sayfa reddi, sicil fişi tarama yükleme, final onay + aktar, chatbot yanıt düzeltme/onay, ayarlar |
| Danışman | Onaylı staj listesini görme/Excel indirme (OBS not girişi için) |
| Staj bürosu | Sisteme girmez; e-posta ile Excel alır. İmzalı onay belgesini komisyon sisteme yükler |
| Sistem yöneticisi | Birim, kullanıcı, takvim, tatil, LLM sağlayıcı ayarları |

## 3. Fonksiyonel Gereksinimler

### F1 — Başvuru
- Form alanları: ad-soyad, öğrenci no, TC, telefon, e-posta, ücret durumu.
- Belgeler: EK-1 (zorunlu). Ücretliyse + EK-2 + Excel. Ücretsiz: 2 evrak; ücretli: 3 kalem.
- KVKK açık rıza kutusu zorunlu ("Bu verilerin işlenmesine onay veriyorum"), zaman damgası + IP ile loglanır.
- Yükleme tarihi saklanır (kural 21 için kritik).

### F2 — YZ Ön Denetim (EK-1, 25 kural)
- Her kural için `doğru / yanlış / belirsiz` + gerekçe.
- Hata varsa otomatik iade + hata listesi öğrenciye.
- Öğrenci itirazı: "imza tam, sistem görmedi" → başvuru `MANUEL_INCELEME` durumuna geçer.
- Uygunsuz belge: EK-1A / "Dönem İçi" → çalışmaya alınmaz (kural 0).

### F3 — Komisyon + Staj Bürosu
- Panelde başvuru listesi, filtre, kural sonuçları, PDF görüntüleyici yan yana.
- Onay / düzeltme talebi (serbest metin + kural seçimi).
- Toplu seçim (8–20) → tek Excel → tek tık e-posta staj bürosuna. Alıcı adresi + gönderim yöntemi ayarlardan değişir.

### F4 — Onay Belgesi + Başlangıç
- Komisyon imzalı/taranmış onay belgesini öğrenci başvurusuna yükler → öğrenciye bildirim + indirme.
- Öğrenci e-Devlet SGK işe giriş kontrolü: sistem dışı, bilgi metni olarak gösterilir.

### F5 — Defter, Sicil Fişi, Final
- Öğrenci taranmış defteri (PDF) yükler.
- YZ: defter özeti + sayfa bazlı notlar (eksik tarih, boş sayfa, imza/kaşe eksik vb.).
- Komisyon sayfa bazlı ret → öğrenci yalnız o sayfaları yeniden yükler (sayfa değiştirme).
- Sicil fişi: elden gelir, komisyon tarayıp arşive yükler.
- Orijinal ıslak imzalı evrak: yalnız sorun çıkınca talep (durum: `ORIJINAL_TALEP_EDILDI`).
- Final onay → "Aktar": ad-soyad, no, başlangıç-bitiş, firma → danışman listesi. Excel çıktısı.

### F6 — Bildirim
- Kanallar yalnız **e-posta** ve **Telegram**; kullanıcı seçer (biri, ikisi).
- Web panelinde durum zaman çizelgesi her zaman görünür. PWA (manifest + offline durum sayfası) opsiyonel.
- Tetikleyiciler: ön onay, hata/eksik, staj bürosuna gönderildi, onay belgesi yüklendi, defter sayfa reddi, komisyon tamamlandı ("Staj süreciniz staj komisyonu tarafından tamamlanmıştır, danışmanınızın not girişi beklenmektedir"), soru cevaplandı, "size verilen yanıt doğrudur".

### F7 — Chatbot (sağ alt köşe)
- Kaynak: (1) staj yönergesi/yönetmelik, (2) geçmiş S-C arşivi, (3) akademik takvim + resmî tatiller.
- Tarih hesapları LLM'e bırakılmaz → **tool call** ile deterministik iş günü hesaplayıcı.
- Konu dışı → "bu konu dışı". Kaynakta yoksa uydurmaz → "yöneticiye iletildi".
- Yeni soru → admin anlık bildirim. Admin yanıtlar → öğrenciye "sorunuz cevaplanmıştır".
- Admin otomatik yanıtı düzeltir veya onaylar (tik) → öğrenciye "size verilen yanıt doğrudur". Onaylı/düzeltilmiş yanıt arşive girer (bir sonraki benzer soruda kaynak).
- Benzer soru kümeleme: aynı dönemde gelen benzer sorular tek yanıtla toplu cevaplanabilir.

### F8 — Değerlendirme Modülü (makale için)
- İki komisyon üyesi aynı belgeleri birbirinden bağımsız kural kural işaretler (birbirinin kararını görmez).
- Sistem kararıyla karşılaştırma yalnız iki üyenin uzlaştığı maddelerde.
- Çıktı: kural bazlı doğruluk, precision/recall, Cohen's kappa (üyeler arası), CSV/Excel export.

## 4. Fonksiyonel Olmayan Gereksinimler

- **KVKK:** açık rıza logu, TC/telefon UI'da maskeli, dosyalar şifreli depolama, rol bazlı erişim, denetim logu (kim neyi gördü), saklama süresi politikası, LLM sağlayıcı soyutlaması (bulut ↔ yerel tek ayar).
- **Performans:** denetim asenkron kuyrukta; başvuru başına hedef < 2 dk (yerel GPU), defter özeti < 5 dk.
- **Yapılandırılabilirlik:** birim (bölüm/fakülte), staj bürosu e-postası, akademik takvim, tatiller, kural aktif/pasif, form sürüm başlık değerleri — hepsi DB'de, admin panelden.
- **Çok kiracılı hazırlık:** tüm tablolarda `unit_id` (bölüm). Başlangıçta tek birim.
- **İzlenebilirlik:** her YZ kararı model adı, prompt sürümü, ham çıktı ile saklanır.

## 5. Teknoloji Yığını

| Katman | Seçim | Neden |
|---|---|---|
| Frontend | Next.js (App Router) + TypeScript + Tailwind + shadcn/ui | Hızlı panel geliştirme, PWA desteği |
| PDF görüntüleme | react-pdf (pdf.js) | Kural sonucu ↔ sayfa yan yana |
| Backend API | FastAPI (Python 3.12), Pydantic v2 | YZ/PDF ekosistemi Python'da |
| ORM / Migrasyon | SQLAlchemy 2 + Alembic | |
| Veritabanı | PostgreSQL 16 + pgvector | İlişkisel veri + chatbot vektör arama tek DB |
| Kuyruk | Redis + Celery | Denetim, defter özeti, e-posta, Telegram işleri |
| Dosya deposu | MinIO (S3 uyumlu, on-prem) | KVKK: veri kurumda |
| PDF analizi | PyMuPDF (render, gömülü resim xref), pikepdf | Kural 19/20/22 "resim olarak yapıştırılmış" tespiti |
| Görüntü | OpenCV, imagehash (pHash) | Düz renkli dikdörtgen zemin, belgeler arası birebir aynı kaşe/imza |
| VLM (prototip) | Claude / Gemini API — **yalnız sahte evrak** | Hızlı başlangıç |
| VLM (üretim) | Qwen2.5-VL / Qwen3-VL 7B sınıfı, Ollama veya vLLM, yerel GPU | KVKK uyumu |
| OCR yedeği | PaddleOCR / Tesseract (tur) | Ucuz mod, VLM çapraz kontrol |
| Embedding | bge-m3 / multilingual-e5 (yerel) | Türkçe RAG |
| Excel | openpyxl | Staj bürosu + danışman listesi |
| E-posta | SMTP (üniversite sunucusu), aiosmtplib, Jinja2 şablon | |
| Telegram | Bot API (python-telegram-bot), deep-link ile hesap eşleme | |
| Auth | JWT (httpOnly cookie) + rol; ileride üniversite SSO/LDAP | |
| Dağıtım | Docker Compose, Caddy/Nginx reverse proxy (HTTPS), fakülte sunucusu | On-prem, KVKK |
| Test | pytest, Playwright e2e, Vitest | |
| CI | GitHub Actions: lint + test | |

## 6. Ana Mimari

```
                ┌──────────────────────────┐
  Tarayıcı ───▶ │  Next.js (web, PWA)      │
                └────────────┬─────────────┘
                             │ REST/JSON
                ┌────────────▼─────────────┐       ┌─────────────┐
                │  FastAPI (api)           │──────▶│ PostgreSQL  │
                │  auth, başvuru, panel,   │       │ + pgvector  │
                │  chatbot, ayarlar        │       └─────────────┘
                └──┬──────────┬────────────┘
                   │ enqueue  │ dosya              ┌─────────────┐
                ┌──▼───────┐  └───────────────────▶│ MinIO       │
                │  Redis   │                       └─────────────┘
                └──┬───────┘
                ┌──▼──────────────────────────────────────────────┐
                │ Celery worker                                   │
                │  audit pipeline · defter özeti · excel · notify │
                └──┬───────────────┬──────────────────┬───────────┘
                   │               │                  │
            ┌──────▼─────┐  ┌──────▼──────┐   ┌───────▼────────┐
            │ LLM Gateway│  │ SMTP        │   │ Telegram Bot   │
            │ (soyutlama)│  └─────────────┘   └────────────────┘
            └──┬──────┬──┘
     prototip  │      │ üretim
        Bulut API    Ollama/vLLM (yerel GPU)
```

### 6.1 Denetim Pipeline'ı (EK-1)

```
PDF yüklendi
 ├─ 1. Ön işleme: PyMuPDF ile sayfa render (300 dpi), metin katmanı, gömülü resim listesi
 ├─ 2. Belge türü (kural 0, VLM): EK-1 mi, EK-1A/Dönem İçi mi
 ├─ 3. Alan çıkarımı (VLM → JSON şema): öğrenci, firma, yetkili, tarihler, E/H alanları,
 │     kaşe içeriği (telefon/e-posta/firma adı), başlık kutusu 5 alan
 ├─ 4. Kural motoru (deterministik, saf Python): 1–8, 11–18, 21, 26
 ├─ 5. Model kararları (VLM, ikinci çağrı, gerekçeli): 9, 10, 25
 ├─ 6. Model + PDF incelemesi: 19, 20, 22
 │     ├─ VLM: kaşe/imza var mı, ıslak mı
 │     ├─ PDF: imza/kaşe kutusu bölgesinde ayrı gömülü resim var mı
 │     ├─ OpenCV: düz renkli dikdörtgen zemin, keskin kenar, çözünürlük farkı
 │     └─ pHash: aynı görüntü başka belgelerde var mı (DB'de hash tablosu)
 └─ 7. Sonuç birleştirme → AuditResult (kural, karar, gerekçe, güven, kaynak)
        → durum geçişi + bildirim
```

Kural tipi eşlemesi (dokümandaki sınıflandırma):

| Tip | Kurallar |
|---|---|
| Kuralla karar (kod) | 1, 2, 3, 4, 5, 6, 7, 8, 11, 12, 13, 14, 15, 16, 17, 18, 21, 26 |
| Modelle karar (VLM) | 0, 9, 10, 25 |
| Model + PDF incelemesi | 19, 20, 22 |
| Kaldırılan | 23 (iptal), 24 (0 ile birleşti) |

Ortak doğrulayıcılar (`validators/`): boş değer, E/H alanı, tarih biçimi (gg.aa.yyyy, /, -, yazıyla ay, takvimde var), e-posta, telefon (sabit 2/3/4, cep 5, 850, 444+7 hane), kaşe istisnası, TC checksum, öğrenci no `YYYY13709NNN` (2015 ≤ YYYY ≤ bu yıl), ad-soyad (unvan + noktalı tek harf kısaltma desteği kural 15'te).

Kural 26 iş günü hesabı: `AcademicCalendar` + `Holiday` tablolarından; cumartesi = E ise cumartesi dahil; bahar bütünleme sonrası başlama, güz başlangıcından önce bitiş; tam 20 iş günü.

### 6.2 Başvuru Durum Makinesi

```
TASLAK → YUKLENDI → YZ_DENETIMDE ─┬─▶ YZ_HATALI ──(öğrenci düzeltir)──▶ YUKLENDI
                                  │      └──(öğrenci itiraz)──▶ MANUEL_INCELEME
                                  └─▶ YZ_UYGUN
YZ_UYGUN / MANUEL_INCELEME → KOMISYON_INCELEMEDE ─┬─▶ DUZELTME_ISTENDI → YUKLENDI
                                                  └─▶ ONAYLANDI
ONAYLANDI → BUROYA_GONDERILDI → ONAY_BELGESI_YUKLENDI → STAJDA
STAJDA → DEFTER_YUKLENDI → DEFTER_INCELEMEDE ─┬─▶ DEFTER_REVIZYON → DEFTER_YUKLENDI
                                              └─▶ DEFTER_ONAYLANDI
DEFTER_ONAYLANDI (+ sicil fişi arşivde) → TAMAMLANDI (danışman listesine aktarıldı)
Her durumda: ORIJINAL_TALEP_EDILDI yan bayrağı
```

Her geçiş: `StatusHistory` kaydı + bildirim olayı.

### 6.3 Chatbot Akışı

```
Soru → konu sınıflandırıcı (staj ile ilgili mi?) ──hayır──▶ "Bu konu dışı."
  └─evet─▶ RAG: yönerge chunk'ları + onaylı geçmiş S-C (pgvector, top-k)
        └─▶ LLM (tool: is_gunu_hesapla, akademik_takvim_getir, bugun)
             └─▶ kaynak yeterli mi? (alıntı zorunlu, güven eşiği)
                  ├─ evet → yanıt + kaynak gösterimi, admin kuyruğuna "doğrulanmadı"
                  └─ hayır → "Sorunuz yöneticiye iletildi" + admin bildirimi
Admin: düzelt / onayla → öğrenciye bildirim → S-C arşivine eklenir (embedding)
```

## 7. Veri Modeli (çekirdek tablolar)

- `unit` (bölüm/fakülte, ayarlar JSON: staj bürosu e-posta, gönderim yöntemi)
- `user` (rol, unit_id, e-posta, telegram_chat_id, bildirim tercihleri)
- `student_profile` (öğrenci no, TC — şifreli kolon, telefon, danışman_id)
- `consent_log` (user, metin sürümü, zaman, IP)
- `application` (öğrenci, dönem, ücretli mi, firma adı, başlangıç/bitiş, durum)
- `document` (application, tür: EK1/EK2/EXCEL/ONAY_BELGESI/DEFTER/SICIL_FISI, sürüm, MinIO key, sha256, yükleme zamanı)
- `audit_run` (document, model, prompt sürümü, süre, ham çıktı)
- `audit_result` (audit_run, kural_no, karar, gerekçe, güven, karar_kaynağı)
- `extracted_field` (audit_run, alan, değer, bbox, sayfa)
- `image_fingerprint` (document, tür: kaşe/imza, pHash) — kural 19/20/22 tekrar tespiti
- `notebook_page` (document, sayfa no, durum, ret nedeni, YZ notu)
- `bureau_batch` (gönderen, zaman, alıcı, Excel key, application listesi)
- `status_history` (application, eski, yeni, aktör, not)
- `notification` (user, kanal, olay, içerik, gönderim durumu)
- `chat_question` / `chat_answer` (kaynak: AUTO/ADMIN, durum: BEKLIYOR/DOGRULANDI/DUZELTILDI, alıntılar)
- `knowledge_chunk` (kaynak doküman, metin, embedding vector)
- `academic_calendar` (eğitim yılı, bahar final, bütünleme, yaz okulu, güz başlangıcı)
- `holiday` (tarih aralığı, ad, yarım gün mü)
- `rule_config` (kural_no, aktif, parametreler — örn. 20 gün, form sürüm değerleri)
- `evaluation_label` (değerlendirici, document, kural_no, karar) — F8
- `audit_log` (kim, ne, hangi kayıt, zaman)

## 8. Repo Yapısı

```
StajWebSitesi/
├─ apps/
│  ├─ web/                    # Next.js
│  │  ├─ app/(student)/       # başvuru, durum, defter, chatbot
│  │  ├─ app/(admin)/         # panel, toplu gönderim, defter inceleme, S-C kuyruğu, ayarlar, değerlendirme
│  │  ├─ app/(advisor)/       # danışman listesi
│  │  └─ components/
│  └─ api/                    # FastAPI
│     ├─ app/
│     │  ├─ core/             # config, security, db, storage
│     │  ├─ models/           # SQLAlchemy
│     │  ├─ schemas/          # Pydantic
│     │  ├─ routers/          # auth, applications, documents, admin, chat, settings, evaluation
│     │  ├─ services/
│     │  │  ├─ audit/
│     │  │  │  ├─ pipeline.py
│     │  │  │  ├─ extraction.py      # VLM → JSON
│     │  │  │  ├─ validators.py      # ortak tanımlar
│     │  │  │  ├─ rules/             # r00.py … r26.py (her kural ayrı, test edilebilir)
│     │  │  │  ├─ pdf_forensics.py   # gömülü resim, zemin, pHash
│     │  │  │  └─ workdays.py        # kural 26
│     │  │  ├─ llm/                  # gateway: base, anthropic, gemini, ollama
│     │  │  ├─ notebook/             # defter özeti, sayfa analizi
│     │  │  ├─ chat/                 # RAG, sınıflandırıcı, tool'lar
│     │  │  ├─ notify/               # email, telegram, olay → şablon
│     │  │  └─ export/               # excel
│     │  ├─ workers/          # celery tasks
│     │  └─ state_machine.py
│     ├─ alembic/
│     └─ tests/
│        ├─ fixtures/         # sahte EK-1 PDF'leri (19 örnekle aynı hata tipleri)
│        ├─ test_validators.py
│        ├─ test_rules_*.py
│        └─ test_workdays.py
├─ infra/
│  ├─ docker-compose.yml      # web, api, worker, postgres, redis, minio, ollama(ops.)
│  └─ Caddyfile
├─ data/seed/                 # akademik takvim, tatiller, kural config, yönerge metni
├─ scripts/                   # sahte evrak üretici, toplu değerlendirme
└─ docs/
```

## 9. Kod Yazma Planı (2–3 hafta)

### Faz 0 — Ön çalışma / Spike (gün 1–2)
- [ ] Bölüm şablonundan **sahte** EK-1 üret (script): 19 örnekteki hata tiplerini kapsayan 10–15 PDF (resim olarak yapıştırılmış kaşe, eksik telefon, 99'lu TC, yanlış tarih aralığı, EK-1A, revizyon karışıklığı vb.).
- [ ] VLM'e alan çıkarımı denemesi (bulut API, sahte veri) → JSON şema doğruluğu ölç.
- [ ] PyMuPDF ile gömülü resim tespiti PoC.
- [ ] Karar: hangi kurallar VLM, hangileri OCR'la yeterli. 3–5 saatlik rapor (`docs/spike.md`).

### Faz 1 — İskelet (gün 2–4)
- [ ] Monorepo, Docker Compose (postgres, redis, minio), FastAPI + Next.js boilerplate.
- [ ] Alembic şema (Bölüm 7), seed: takvim, tatil, kural config.
- [ ] Auth + roller, KVKK rıza ekranı + log.
- [ ] Dosya yükleme → MinIO, sha256, yükleme zamanı.
- [ ] CI: ruff, mypy, pytest, eslint.

### Faz 2 — Kural Motoru (gün 3–6) — **TDD**
- [ ] `validators.py` + birim testleri (doküman örnekleri test vakası olur):
  - öğrenci no: `202313709045` ✓, `201213709045` ✗, `20231370904` ✗
  - telefon: `0850 222 07 24` ✓, `+90 216 234 3410` ✓, `444 1 234` ✓, `612 1400` ✗
  - TC checksum + 99 → uyruk zorunlu
  - tarih: `03.08.2026`, `03/08/2026`, `03-08-2026`, `3 Ağustos 2026`, geçersiz gün
- [ ] `workdays.py`: `03.08–28.08.2026` = 20 ✓; `20.07–21.08.2026` = 25 ✗; `21.09–13.10.2026` güz çakışması ✗; 15 Temmuz, 30 Ağustos, Kurban Bayramı, 28 Ekim yarım gün.
- [ ] r01…r26 kural modülleri, ortak arayüz: `evaluate(fields, ctx) -> RuleResult(verdict, reason)`.

### Faz 3 — YZ Denetim Pipeline (gün 5–9)
- [ ] LLM gateway (provider interface; `.env` ile bulut/yerel seçimi).
- [ ] Alan çıkarım prompt + Pydantic şema + retry/validation.
- [ ] Model kuralları 0, 9, 10, 25.
- [ ] `pdf_forensics.py`: gömülü resim, OpenCV zemin/kenar, pHash + `image_fingerprint`.
- [ ] Kural 19, 20, 22 birleştirme.
- [ ] Celery task + durum geçişi + öğrenciye hata listesi; itiraz akışı.
- [ ] Sahte evrak kümesinde doğruluk raporu (script).

### Faz 4 — Komisyon Paneli + Staj Bürosu (gün 7–11)
- [ ] Başvuru listesi, filtre, detay: PDF + kural sonuçları yan yana, override.
- [ ] Onay / düzeltme talebi.
- [ ] Toplu seçim → openpyxl Excel → SMTP gönderim; `bureau_batch` kaydı. Ayarlar: alıcı adres.
- [ ] Onay belgesi yükleme → öğrenciye.

### Faz 5 — Bildirim (gün 9–11)
- [ ] Olay → şablon eşlemesi (Bölüm 3/F6 mesajları).
- [ ] E-posta (SMTP + Jinja2), Telegram bot (`/start <token>` eşleme).
- [ ] Kullanıcı tercih ekranı, gönderim retry, `notification` logu.

### Faz 6 — Defter + Sicil + Final (gün 10–13)
- [ ] Defter PDF yükleme, sayfa ayrıştırma, VLM sayfa notu + özet.
- [ ] Sayfa bazlı ret → yalnız o sayfaları yeniden yükleme (PDF birleştirme).
- [ ] Sicil fişi arşiv yükleme.
- [ ] Final onay + "Aktar" → danışman listesi + Excel; tamamlandı bildirimi.
- [ ] Orijinal evrak talebi bayrağı.

### Faz 7 — Chatbot (gün 11–15)
- [ ] Yönerge + geçmiş S-C ingest (veri hocadan gelecek hafta) → chunk + embedding.
- [ ] Konu sınıflandırıcı, RAG, tool'lar (iş günü, takvim, bugün).
- [ ] "Uydurma yok" kuralı: alıntısız yanıt reddedilir → admin kuyruğu.
- [ ] Admin S-C kuyruğu: düzelt / onayla / toplu yanıt → bildirim.
- [ ] Sağ alt köşe widget.

### Faz 8 — Değerlendirme + Sağlamlaştırma (gün 14–18)
- [ ] F8 etiketleme ekranı, uzlaşı filtresi, metrik/kappa raporu.
- [ ] Yerel model geçişi testi (Ollama + Qwen-VL), bulut ↔ yerel karşılaştırma.
- [ ] Güvenlik: rol testleri, TC şifreleme, audit log, rate limit, dosya tipi/boyut kontrolü.
- [ ] Playwright e2e: öğrenci başvuru → YZ ret → düzelt → onay → büro → defter → tamamlandı.
- [ ] Dağıtım dokümanı, yedekleme.

## 10. Mimari Alternatifler (müşteriye sunum)

| Seçenek | KVKK | Maliyet | Başarım |
|---|---|---|---|
| Yerel GPU + açık VLM | Uyumlu | Yüksek donanım (24 GB VRAM sınıfı kart 400–500 bin TL; daha küçük GPU araştırılmalı) | Yüksek |
| Türkiye içi GPU servisi | Risk azalır | Kullandıkça öde, aylık fatura | Yüksek |
| Klasik OCR + kural | Uyumlu | En ucuz | Düşük (ıslak imza/kaşe zayıf) |
| Bulut LLM API | Ticari kullanımda yasak | Aylık fatura | Yüksek — yalnız prototip/sahte veri |

Önerilen: LLM gateway soyutlamasıyla **prototip bulut → üretim yerel**; deterministik kurallar zaten modelden bağımsız (18/25 kural kodla), model yükü yalnız çıkarım + 7 kural.

## 11. Riskler / Açık Sorular

- Yönerge + geçmiş S-C veri seti henüz yok (hocadan gelecek hafta) → chatbot fazı sonda.
- Islak imza/kaşe tespiti en zor kısım; tarama kalitesine bağlı. Güven düşükse `belirsiz` → manuel.
- 2027-28 akademik takvimi yayımlanmadı → 2027 yaz stajları için bitiş sınırı belirsiz; admin girişine bırak.
- EK-1A (dönem içi) kuralları tanımlı değil → kapsam dışı, ileride ayrı kural seti.
- Defter denetim kuralları tanımlı değil → ilk sürüm özet + sayfa notu; kural seti komisyonla belirlenmeli.
- Kimlik doğrulama: üniversite SSO/LDAP erişimi var mı?
- SMTP: üniversite sunucusu mu, ayrı hesap mı?
- Sunucu/GPU: fakültede mevcut donanım?
