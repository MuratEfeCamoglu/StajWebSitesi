# Dijital Staj Otomasyonu

**🌐 Canlı site: [staj-web-sitesi.vercel.app](https://staj-web-sitesi.vercel.app)**

Staj başvurusundan final onayına kadar süreci yürüten web sitesi: öğrenci belgelerini yükler, yapay zekâ destekli
denetim komisyona yardımcı olur, danışman tamamlanan stajları görür.

> İleri İnternet Programı ders projesidir. Resmî kullanımı yoktur, yalnız sahte verilerle çalışır.

## Teknolojiler
| Bölüm | Klasör | Kullanılanlar |
|---|---|---|
| Web sitesi (arayüz) | [`frontend/`](frontend) | Next.js, React, TypeScript, Tailwind CSS, shadcn/ui |
| Sunucu (API) | [`backend/`](backend) | Python, FastAPI, SQLite / PostgreSQL |
| Yapay zekâ | [`backend/app/ai/`](backend/app/ai) | Gemini ya da Claude |
| Yayın | [`render.yaml`](render.yaml) | Vercel (arayüz), Render (API) |

## Özellikler
- **Öğrenci**: başvuru, formları sitede doldurma, belge ve staj defteri yükleme, süreç takibi
- **Komisyon**: EK-1 denetimi (25 madde), onay ya da düzeltme isteme, staj bürosuna toplu gönderim
- **Danışman**: tamamlanan stajların listesi, Excel indirme
- **Herkes**: girişsiz staj bilgi sayfası ve staj asistanı (chatbot)
- **Bildirimler**: site içi, e-posta ve Telegram

## İçindekiler
- [Siteyi deneme](#siteyi-deneme-öğrenci-komisyon-danışman)
- [Çalıştırma](#çalıştırma)
- [Testler](#testler)
- [Yapı](#yapı)
- [Yayınlama](#yayınlama-backend-render-frontend-vercel)
- Belgeler: [plan](docs/PLAN.md), [sunum senaryosu](docs/DEMO.md)

## Siteyi deneme: öğrenci, komisyon, danışman
[Canlı siteyi aç](https://staj-web-sitesi.vercel.app) (yerelde: http://localhost:3000). Aşağıdaki adımlar birbirinin devamıdır, sırayla yap.

**Hazırlık**
- Demo hesapları yoksa oluştur (`python -m app.seed`, bkz. [Yayınlama](#yayınlama-backend-render-frontend-vercel)). Giriş sayfasındaki
  **Demo hızlı giriş** düğmeleri bu hesaplarla girer:

| Rol | E-posta | Parola |
|---|---|---|
| Öğrenci | `ogrenci@ornek.edu.tr` | `demo1234` |
| Komisyon | `komisyon@ornek.edu.tr` | `demo1234` |
| Danışman | `danisman@ornek.edu.tr` | `demo1234` |

- Aynı tarayıcıda tek rol açık kalır. Öğrenciyi normal pencerede, komisyon ve danışmanı **gizli pencerede** aç.
- Örnek dosyalar: `backend/data/fake_ek1/` ve `backend/data/fake_defter/`. Gerçek belge yükleme.
- Site ilk açılışta yavaşsa Render uyanıyordur; yaklaşık 1 dakika bekle.

### Hızlı deneme: demo öğrencide her şey hazır
Demo öğrenciyle girince başvuru ve form alanları (TC dahil) sahte verilerle dolu gelir; yazmadan ilerle.
Eski başvuru varsa önce **Staj bilgileri** sayfasının altındaki **Demoyu sıfırla** ile sil:
1. **Staj başvurusu yap** → **Başvuruyu oluştur** → **Kaydet ve formları hazırla** → **İmzalı formu yükle**.
2. Başvuru sayfasında **İmzalı EK-1, EK-2 ve Excel'i ekle**: belgeler kayıtlı formdan, temsilî imza ve kaşeyle üretilip komisyona gider.
3. Komisyon başvuruda **EK-1'i denetle** → **Onayla** → büroya gönder.
4. Öğrenci aynı sayfada **Hazır defteri ekle** ve **Hazır sicil fişini ekle**.
5. Komisyon başvuruda **Defteri elle onayla** → **Final onay ve aktar**.

Hatalı belge ve düzeltme akışını görmek için aşağıdaki adımları izle.

### 1. Öğrenci: başvuru yap, hatalı belge yükle
1. Öğrenci olarak gir → **Staj başvurusu yap**.
2. Form: akademik yıl `2026-27`, ücret **Hayır** (demoda **Evet** seçili gelir), firma `Örnek Yazılım A.Ş.`, başlama `02.08.2027`, bitiş `27.08.2027` → **Başvuruyu oluştur**.
3. Açılan form doldurma sayfasını bu denemede atla: üstteki **Başvuru** bağlantısıyla başvuruya dön.
4. **EK-1** satırında **Yükle** → `11_yetkili_imza_yok.pdf`. Beklenen: **Komisyon incelemesinde**.

### 2. Komisyon: belgeyi denetle, düzeltme iste
1. Gizli pencerede komisyon olarak gir → **Başvurular** → *Karar bekleyen* → öğrencinin adına tıkla.
2. Solda belgeyi gör, sağda **EK-1'i denetle**. Beklenen: 20. madde (yetkili imzası) hatalı.
3. **Hatalı maddeleri nota yaz** (ya da kendi notunu yaz) → **Düzeltme iste**.

### 3. Öğrenci: düzeltilmiş belgeyi yükle
1. Sayfayı yenile: durum **Düzeltme istendi**, komisyonun notu görünür.
2. **Yeni sürüm yükle** → `02_gecerli_guncel_surum.pdf`. Durum yeniden **Komisyon incelemesinde** olur.

### 4. Komisyon: onayla, büroya gönder
1. Başvuruyu yenile → **EK-1'i denetle**: hatalı madde çıkmaz. 26. maddenin "Bakmanız gereken" kalması normal:
   2027 güz takvimi henüz girilmedi. → **Onayla**.
2. **Başvurular** → *Büroya gönderilecek* → öğrenciyi işaretle → **Seçilenleri büroya gönder (1)**.
3. `STAJ_DEMO_BURO=1` ise (canlı sitede öyle) durum hemen **Okul onayı verildi** olur. Değilse önce **Ayarlar**'dan büro e-postasını gir,
   gönderdikten sonra başvuruda **Onay belgesi yükle (PDF)** → `sicil_fisi.pdf` (temsilî).
4. **Büro gönderimleri**'nden Excel'i indirip bak.

### 5. Öğrenci: staj defterini yükle
1. Sayfayı yenile: okul onay belgesi görünür.
2. **Staj defteri** → **Defteri yükle** → `defter_sorunlu.pdf`.

### 6. Komisyon: defterde sayfa reddet
1. Başvuruyu yenile; **YZ özeti** arka planda çıkar, bitince kendiliğinden görünür. Beklenen dikkat notları: 3. sayfa boş, 5. sayfa 4.'nün tekrarı.
2. 3. ve 5. sayfayı işaretle, not yaz → **Seçili sayfaları reddet (2)**.

### 7. Öğrenci: yalnız reddedilen sayfaları yükle
Sayfayı yenile → **Düzeltilmiş 2 sayfayı yükle** → `defter_duzeltme.pdf`. Aynı bölümde **Sicil fişi** → **Yükle** → `sicil_fisi.pdf`.

### 8. Komisyon: stajı tamamla
1. Başvuruyu yenile → **Defteri elle onayla** (YZ özetini beklemek gerekmez).
2. **Sicil fişi** satırında **Aç** ile öğrencinin yüklediği fişe bak.
3. **Final onay ve aktar** → durum **Tamamlandı**.

### 9. Danışman: listeyi gör
1. Gizli pencerede komisyondan çık, danışman olarak gir → **Tamamlanan stajlar**.
2. Öğrenci listede olmalı. Dönem seç → **Excel indir**. Danışman başvuru ayrıntısını ve belgeleri göremez.

### Chatbot (öğrenci + komisyon)
1. Öğrenci ekranında sağ alttaki **Soru sor**: "Staj kaç iş günü olmalı?" → toplam 40, her staj 20 iş günü; "Yarın hava nasıl olacak?" → konu dışı.
2. "Staj yerim yurt dışında olursa vize masrafını kim karşılar?" → komisyona iletilir.
3. Komisyon → **Öğrenci soruları** → yanıtı yaz → **Yanıtla ve bildir**. Öğrenci yanıtı **Bildirimler**'de görür.

Beklenen sonuçlar sahte YZ (`fake`) içindir. Gemini ya da Claude gerçek okuma yapar: bazı maddeler ve özet metni farklı çıkabilir.
Ön denetim hiç sonuç vermezse **Süreç geçmişi**'ndeki nota bak (ör. kota doldu); komisyon **YZ denetimini yeniden çalıştır** ile tekrar dener.
13.07.2027'den sonra denenirse 21. madde (20 gün önce teslim) hatalı çıkar; backend'e `STAJ_DEMO_TODAY=2027-07-01` ekle.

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
uv yoksa pip ile (Python 3.12+; `backend/requirements.txt`, `uv export --no-dev --no-hashes --no-emit-project` ile üretildi):
```powershell
cd backend
python -m venv .venv
.venv\Scripts\Activate.ps1          # Linux/macOS: source .venv/bin/activate
pip install -r requirements.txt
python -m app.seed
python -m uvicorn app.main:app --reload
```
Swagger: http://127.0.0.1:8000/docs — demo kullanıcıları: `komisyon@ornek.edu.tr` / `danisman@ornek.edu.tr`, parola `demo1234`.

Demo akışı (Swagger'da sağ üstten **Authorize** ile token girilir):
1. `POST /auth/register` (öğrenci, `kvkk_onay: true`) → token
2. `POST /applications` → `TASLAK`
3. `POST /applications/{id}/documents` (`doc_type=EK1`, PDF) → `YUKLENDI`
4. Komisyon `POST /auth/login` → `POST /applications/{id}/audit/ai` (YZ ile denetle) ya da
   `POST /applications/{id}/audit/manual` (alanları elle gir). Denetim durumu değiştirmez.
5. `GET /applications/{id}` → belgeler, durum geçmişi; komisyona ayrıca son denetim (25 madde + gerekçe)
6. `POST /applications/{id}/decision` → onay ya da düzeltme

## Formları sitede doldurma
Öğrenci başvuruyu oluşturunca `/basvurular/{id}/form` açılır; bilgiler bir kez girilir:
`PUT /applications/{id}/form` (kaydet + kural denetimi), `POST /applications/{id}/form/EK1|EK2` (dolu resmî PDF).
Öğrenci PDF'i yazdırıp imzalatır/kaşeletir ve taramasını yükler. Ücretli stajda EK-3 Excel'i başvuruya kendiliğinden eklenir.
TC kimlik no taslakta saklanmaz, her seferinde sorulur (EK-3 Excel'inin içinde yer alır).

Tatiller `backend/app/audit/calendar.py` içindedir; 2028 ve sonrası dinî bayramlar hesaplamaya dayanır, Diyanet takvimi
yayımlanınca kontrol edip `RELIGIOUS_CONFIRMED_UNTIL` değerini artırın.

## YZ denetimi (Adım 3)
Yükleme denetim başlatmaz: komisyon başvuru ayrıntısında **EK-1'i denetle** der. Sonucu yalnız komisyon görür;
öğrenciye komisyonun kararı ve notu gider. Yeni EK-1 sürümü yüklenince eski sonuç geçersiz olur.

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
Sonra `data/fake_ek1/*.pdf` dosyalarından birini EK-1 olarak yükle, komisyon hesabıyla denetle.

Doğruluk raporu (madde madde isabet; `--provider claude` gerçek API çağrısı yapar, ücretlidir):
```bash
cd backend && uv run python scripts/accuracy_report.py data/fake_ek1 --provider fake
```

| Ortam değişkeni | Varsayılan | Anlamı |
|---|---|---|
| `STAJ_LLM_PROVIDER` | `claude` | `claude`, `gemini` ya da `fake` |
| `GEMINI_API_KEY` | – | `gemini` için Google AI Studio anahtarı |
| `STAJ_FAKE_DIR` | — | sahte sağlayıcının `*.extraction.json` klasörü |
| `STAJ_LLM_MODEL` / `STAJ_LLM_EFFORT` | `claude-opus-5-5` (Gemini: `gemini-helium`) / `high` | model ve düşünme düzeyi |
| `STAJ_DEFTER_EFFORT` | `low` | defter özetinin düşünme düzeyi (yükseltmek özeti yavaşlatır) |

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
Arayüz: Next.js + TypeScript, Tailwind CSS, shadcn/ui, Motion + Magic UI (Number Ticker), Lucide, Recharts.

http://localhost:3000 — girişsiz staj bilgi sayfası (yönerge, SSS, belgeler, takvim: `GET /bilgi`); giriş sayfasında demo hızlı giriş (öğrenci, komisyon, danışman).
Öğrenci akışı: kayıt (KVKK onayı zorunlu, öğrenci no `YYYY13709NNN`) → başvuru (dönem, ücretli mi)
→ belge yükleme (ücretsiz: EK-1; ücretli: EK-1 + EK-2 + Excel) → komisyon incelemesi
→ onay ya da komisyonun notuyla düzeltme → süreç geçmişi.

Backend adresi farklıysa `frontend/.env.local` içine `NEXT_PUBLIC_API_URL=...` (örnek: `frontend/.env.example`).
Backend izinli kökenler: `STAJ_CORS_ORIGINS` (varsayılan `http://localhost:3000,http://127.0.0.1:3000`).

Not: sahte EK-1'ler 2027 yaz stajı içindir (02–27.08.2027); 13.07.2027'ye kadar bugünün tarihiyle yüklenebilir.
Daha sonraki bir sunumda backend'i `STAJ_DEMO_TODAY=2027-07-01` ile başlat: denetim yükleme tarihini bu gün sayar.

## Komisyon paneli + staj bürosu (Adım 5)
Demo kullanıcısı: `cd backend && uv run python -m app.seed` → `komisyon@ornek.edu.tr` / `demo1234`.

- **Başvurular** (`/komisyon`): sekmeler (karar bekleyen / büroya gönderilecek / büroda / okul onayı verildi), öğrenci, denetim özeti.
- **Detay** (`/komisyon/{id}`): solda PDF, sağda **EK-1'i denetle** ve kural sonuçları.
  Karar: **Onayla** (zorunlu belgeler tamsa) ya da **Düzeltme iste** (not zorunlu, öğrenci görür).
  Onaydan sonra öğrenci belge değiştiremez; komisyon onayı geri alıp düzeltme isteyebilir.
- **Ayarlar**: staj bürosu e-posta adresi.
- **Toplu gönderim**: "Büroya gönderilecek" sekmesinde seç → tek Excel (öğrenci no, ad, TC, firma, tarihler, gün sayısı)
  → büroya e-posta → durum `Staj bürosunda`. Geçmiş + Excel indirme: **Büro gönderimleri**.
- **Demo büro onayı**: backend `STAJ_DEMO_BURO=1` ile başlarsa büroya gönderilen başvuru hemen `Okul onayı verildi` olur
  (temsilî onay belgesi eklenir; büro e-postası girilmemişse `buro@ornek.edu.tr` kullanılır).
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

## Gereksinim belgesine uyum (Aralık 2026)
- **Başvuru**: hesaba giriş yeterli; belgedeki başvuru öncesi ek kimlik doğrulama (§3.3, FR-04) istek üzerine kaldırıldı.
  TC yalnız EK-1/EK-2/EK-3 doldurulurken sorulur (algoritma denetimi), saklanmaz.
- **Paneller**: `GET /panel/ogrenci` (yapılacaklar, önemli tarihler, son bildirimler), `GET /panel/komisyon` (bekleyen iş sayıları).
- **Bildirim merkezi**: sistem içi bildirimler (`delivery="sistem"`), `GET /notifications/okunmamis`, `POST /notifications/okundu`.
- **Arama**: `GET /applications?q=` (ad, numara, e-posta, firma), `GET /chat/sorular?q=`.
- **Ayarlar** (komisyon): `/ayarlar/kaynaklar` (yönerge/SSS), `/ayarlar/donemler` (staj takvimi), `/ayarlar/kullanicilar` (personel ve rol).

## Defter + final aktarım (Adım 7)
Okul onayından sonra akış:

1. **Öğrenci** staj bitince defteri tek PDF olarak yükler (`POST /applications/{id}/defter`). YZ özeti arka planda çıkar:
   genel özet + sayfa sayfa not; boş/okunamayan ya da başka sayfanın tekrarı olan sayfalara **dikkat** notu düşer.
2. **Komisyon** detay ekranında defteri, özeti ve sayfa listesini görür; kabul etmediği sayfaları işaretleyip
   not yazar → **Seçili sayfaları reddet** (`POST …/defter/revision`). Öğrenciye "3, 5. sayfaları kabul edilmedi…" bildirimi gider.
3. **Öğrenci** yalnız o sayfaları (aynı sayıda, aynı sırayla tek PDF) yükler (`POST …/defter/pages`);
   sistem bunları defterdeki yerlerine koyup yeni sürüm üretir ve özeti yeniler.
4. **Komisyon** defteri **Defteri elle onayla** ile kabul eder; YZ özeti beklenmez (`POST …/defter/accept`, durum `DEFTER_KABUL_EDILDI`; öğrenci artık defteri değiştiremez),
   öğrencinin yüklediği sicil fişine bakar (`POST …/sicil-fisi`, yalnız öğrenci)
   → **Final onay ve aktar** (`POST …/complete`; toplu: `POST /transfers/batch`, her başvuru ayrı değerlendirilir). Öğrenciye "Staj süreciniz staj komisyonu tarafından tamamlanmıştır,
   danışmanınızın not girişi beklenmektedir" bildirimi gider.
5. **Danışman** (`/danisman`) ortak listede öğrenci no, ad soyad, dönem, firma, başlama/bitiş tarihini görür,
   dönem seçip Excel indirir (`GET /transfers`, `GET /transfers.xlsx`). Danışman başvuru ayrıntısına erişemez.

Sahte defterler (`backend/data/fake_defter/`): `defter_temiz.pdf` (6 sayfa), `defter_sorunlu.pdf` (3. sayfa boş,
5. sayfa 4.'nün tekrarı), `defter_duzeltme.pdf` (düzeltilmiş 3. ve 5. sayfa), `sicil_fisi.pdf`.
Yeniden üretmek için: `cd backend && uv run python scripts/make_fake_defter.py`.
Gerçek Claude özeti `STAJ_LLM_PROVIDER` ile seçilir (EK-1 ile aynı); sahte sağlayıcı yalnız metin katmanına bakar.

| Değişken | Varsayılan | |
|---|---|---|
| `STAJ_MAX_DEFTER_MB` | `30` | defter PDF'i için boyut sınırı (diğer belgeler `STAJ_MAX_UPLOAD_MB`) |

## Herkese açık staj sayfası
`/` giriş istemez: süreç adımları, önemli tarihler, resmî belgeler (`GET /bilgi/belge/{dosya}`, `backend/data/kaynak/`),
kurallar (`yonerge.md`), SSS, takvim, iletişim ve girişsiz chatbot (`POST /chat/genel`, hiçbir şey kaydetmez).
Giriş yalnız "Staj başvurusu yap" ya da panel için istenir (`/giris?next=...` ile geri döner).

## Chatbot (Adım 8)
Öğrenci ekranlarında sağ altta **Soru sor** düğmesi (`POST /chat`). Bilgi kaynağı prompt'a metin olarak girer
(vektör DB yok): bölümün resmî belgelerinden derlenen yönerge `backend/data/chat/yonerge.md` (asılları `backend/data/kaynak/`), geçmiş soru-cevaplar `backend/data/chat/sss.md`,
bölümün staj sistemindeki yanıtlanmış sorular `backend/data/chat/soru_cevap.md` (ana sayfada listelenmez)
(+ komisyonun "bilgi kaynağına ekle" dediği yanıtlar) ve kural motorundaki staj takvimi/tatiller.

| Soru türü | Davranış |
|---|---|
| Bilinen (yönerge/SSS'de var) | doğrudan yanıt |
| Tarih / iş günü | model `is_gunu_say` aracını çağırır → kural motorunun iş günü fonksiyonu sayar |
| Konu dışı | sabit metin: "Bu konu dışı…" |
| Bilinmeyen (ya da model hatası) | soru komisyona düşer, öğrenciye "iletildi" denir |

Komisyon `/komisyon/sorular` ekranında yanıtlar ya da yanıtı düzeltir (`POST /chat/sorular/{id}/yanit`);
öğrenciye "Sorunuz yanıtlandı" / "Sorunuzun yanıtı düzeltildi" bildirimi gider. Öğrenci kendi sorularını widget'taki
"Komisyona sorduklarım" listesinde görür (`GET /chat/sorularim`).

Demo (sahte sağlayıcı): "Staj kaç iş günü olmalı?" → yanıt; "Yarın hava nasıl olacak?" → konu dışı;
"Staj yerim yurt dışında olursa vize masrafını kim karşılar?" → komisyona iletildi;
"15.07.2027 ile 21.07.2027 arası kaç iş günü?" → 4 iş günü.

| Değişken | Varsayılan | |
|---|---|---|
| `STAJ_CHAT_EFFORT` | `low` | chatbot düşünme seviyesi |
| `STAJ_CHAT_MODEL` | `gemini-3.5-flash-lite` | yalnız Gemini: sohbet için hızlı model; 40 saniyede yanıt gelmezse soru komisyona düşer |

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
  defter.py       defter özeti (Claude / sahte), sayfa değiştirme
  chat.py         chatbot: bilgi kaynağı, iş günü aracı (Claude / sahte)
backend/scripts/  sahte EK-1 ve defter üretici, doğruluk raporu
backend/data/fake_ek1/  13 sahte EK-1 + etiketler
backend/data/fake_defter/  sahte defterler + sicil fişi
backend/app/
  main.py         FastAPI uygulaması
  models.py       SQLite tabloları (kullanıcı, başvuru, belge, durum geçmişi, denetim)
  auth.py         parola + bearer token, rol kontrolü
  office.py       büro Excel'i + e-posta (SMTP ya da outbox)
  notify.py       durum → mesaj şablonu, e-posta / Telegram gönderimi
  defter.py       defter bilgisi, özet kaydı, sayfa ret talepleri
  workflow.py     başvuru durum makinesi
  routers/        /auth, /applications (+ karar, onay belgesi, defter, sicil fişi, final), /settings, /batches,
                  /notifications, /transfers, /chat
  seed.py         demo kullanıcıları
backend/tests/    dokümandaki örneklerle testler
frontend/src/
  lib/api.ts          backend istemcisi (token localStorage'da)
  lib/labels.ts       durum / belge / karar etiketleri
  components/Shell.tsx  oturum + rol kontrolü, üst çubuk
  app/giris/          giriş + öğrenci kaydı (KVKK)
  app/basvurular/     başvuru listesi, yeni başvuru, detay (belgeler, defter, geçmiş)
  app/basvurular/bildirimler/  kanal seçimi (e-posta / Telegram), deneme mesajı, gelen bildirimler
  app/komisyon/       liste + toplu gönderim, detay (PDF + kurallar + karar + defter/sicil/aktar), ayarlar, gönderimler
  app/danisman/       tamamlanan stajlar listesi, dönem filtresi, Excel
```

## Yayınlama: backend Render, frontend Vercel
Backend'i kökteki `render.yaml` tanımlar; frontend için Vercel'de yalnız `frontend/` klasörü seçilir.

1. **Veritabanı**: neon.tech'te Postgres aç (Frankfurt), bağlantı adresini kopyala. Render'ın ücretsiz Postgres'i 30 günde kapanır.
2. **Frontend**: vercel.com → **Add New → Project** → bu repo → **Root Directory: `frontend`**. Yayınla, adresi not et
   (ör. `https://staj.vercel.app`). Backend henüz yokken giriş çalışmaz.
3. **Belge deposu**: Vercel → **Storage** → **private** Blob deposu; deponun `BLOB_READ_WRITE_TOKEN` değerini kopyala.
4. **Backend**: render.com → **New → Blueprint** → bu repo. Sorulan değerler:
   - `GEMINI_API_KEY`: aistudio.google.com'dan alınan anahtar
   - `DATABASE_URL`: 1. adımdaki adres
   - `BLOB_READ_WRITE_TOKEN`: 3. adımdaki değer. Boş kalırsa yüklenen belgeler servis her uyuduğunda silinir.
   - `STAJ_CORS_ORIGINS`: 2. adımdaki adres (birden çoksa virgülle)
5. Render adresini (ör. `https://staj-backend.onrender.com`) Vercel'de `NEXT_PUBLIC_API_URL` olarak ekle, **Redeploy** yap.
6. Demo kullanıcıları (bir kez, kendi bilgisayarından):
```powershell
cd backend
$env:DATABASE_URL = "postgresql://..."
uv run python -m app.seed
```

Bilinmesi gerekenler:
- Ücretsiz Render servisi 15 dakika istek gelmezse uyur; sonraki ilk istek yaklaşık 1 dakika sürer. Sunumdan önce `/health` adresini aç.
  Ana sayfa bundan etkilenmez: içeriği Vercel'de önbellektedir, saatte bir yenilenir. Giriş ve panelin de beklememesi için
  bir izleme servisi (ör. UptimeRobot, cron-job.org) `/health` adresini 10 dakikada bir çağırsın.
- Ücretsiz Render 25, 465 ve 587 portlarını kapatır: e-posta için başka port veren bir SMTP sağlayıcısı (ör. 2525) gerekir.
- Vercel önizleme adresleri `STAJ_CORS_ORIGINS` içinde olmadığından backend'e erişemez; asıl adresi kullan.
- `render.yaml` YZ için Gemini kurar. Ücretsiz kota dolunca denetim ve chatbot kota yenilenene kadar yanıt veremez.
- Ücretsiz Gemini kotasında Google gönderilen belgeleri ürünlerini geliştirmek için kullanabilir: gerçek öğrenci belgesi yükleme.
- Demo parolası bu dosyada yazılı: siteyi yalnız sahte verilerle kullan.

## Alternatif: ikisi de Vercel'de
Kökteki `vercel.json` frontend ve backend'i tek projede, tek adreste yayınlar (Vercel Services, beta): `/api/*` → FastAPI, kalanı → Next.js.

1. vercel.com → **Add New → Project** → bu repo. **Root Directory** repo kökü kalır.
2. Ortam değişkenleri: `NEXT_PUBLIC_API_URL=/api`. Sahte YZ ile demo için ayrıca `STAJ_LLM_PROVIDER=fake`,
   `STAJ_FAKE_DIR=data/fake_ek1`, `STAJ_DEMO_BURO=1`. Gerçek YZ için bunlar yerine `ANTHROPIC_API_KEY`.
3. **Storage**: Postgres (Neon) ve **private** Blob deposu ekleyip projeye bağla; `DATABASE_URL` ve Blob kimliği kendiliğinden gelir.
4. Yeniden yayınla (**Redeploy**): değişkenler yalnız yeni yayında geçerli olur.
5. Demo kullanıcıları (bir kez, kendi bilgisayarından; adres Neon panelinden):
```powershell
cd backend
$env:DATABASE_URL = "postgresql://..."
uv run python -m app.seed
```

Vercel'deki farklar (`VERCEL` değişkeni görülünce kendiliğinden):
- Belgeler Blob'da, veriler Postgres'te durur; yerel `staj.db` ve `storage/` taşınmaz.
- Yükleme sınırı 4 MB (Vercel istek sınırı 4,5 MB); defter taramasını sıkıştır.
- YZ denetimi ve defter özeti yanıttan önce biter, yani gerçek modelde yükleme uzun sürer.
- SMTP / Telegram ayarı yoksa iletiler gönderilmez; yalnız sistem içi bildirim görünür.
- Demo parolası bu dosyada yazılı: siteyi yalnız sahte verilerle kullan.

Testleri Postgres'te koşmak için `STAJ_TEST_DATABASE_URL` (boş veritabanı; tablolar silinir).
