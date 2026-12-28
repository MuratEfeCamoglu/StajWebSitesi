# Sunum demosu — Dijital Staj Otomasyonu

Süre: ~12 dk. API anahtarı gerekmez (sahte YZ sağlayıcı). Tüm veriler sahte.

## 0. Hazırlık (sunumdan önce, bir kez)

```bash
cd backend && uv sync
```
```bash
cd frontend && npm install
```

Temiz demo veritabanı (geliştirme `staj.db`'ne dokunmaz):
```bash
cd backend && rm -rf demo_data && mkdir demo_data
```
```bash
cd backend && STAJ_DATABASE_URL=sqlite:///demo_data/staj.db STAJ_STORAGE_DIR=demo_data/storage uv run python -m app.seed
```

## 1. Sunucuları başlat (2 terminal)

Terminal 1 — backend:
```bash
cd backend && STAJ_DATABASE_URL=sqlite:///demo_data/staj.db STAJ_STORAGE_DIR=demo_data/storage STAJ_LLM_PROVIDER=fake STAJ_FAKE_DIR=data/fake_ek1 uv run uvicorn app.main:app
```
Terminal 2 — frontend:
```bash
cd frontend && npm run dev
```

### Windows PowerShell
`VAR=değer komut` ve `&&` PowerShell'de çalışmaz. Değişkenler `$env:` ile, o terminal açık kaldıkça geçerli.

Hazırlık (`backend` klasöründe):
```powershell
cd backend
uv sync
Remove-Item -Recurse -Force demo_data -ErrorAction SilentlyContinue
New-Item -ItemType Directory demo_data
$env:STAJ_DATABASE_URL = "sqlite:///demo_data/staj.db"
$env:STAJ_STORAGE_DIR = "demo_data/storage"
uv run python -m app.seed
```
Terminal 1 — backend (aynı terminalde devam edilebilir):
```powershell
$env:STAJ_DATABASE_URL = "sqlite:///demo_data/staj.db"
$env:STAJ_STORAGE_DIR = "demo_data/storage"
$env:STAJ_LLM_PROVIDER = "fake"
$env:STAJ_FAKE_DIR = "data/fake_ek1"
uv run uvicorn app.main:app
```
Terminal 2 — frontend (proje kökünden):
```powershell
cd frontend
npm install
npm run dev
```

Sahte EK-1'ler 2027 yaz stajı içindir ve 13.07.2027'ye kadar bugünün tarihiyle yüklenebilir. Daha sonra sunulacaksa
`STAJ_DEMO_TODAY=2027-07-01` ekle; yoksa 21. madde (20 gün önce teslim) her belgede hatalı çıkar.

## 2. Tarayıcı düzeni

Token `localStorage`'da: aynı adreste iki rol aynı anda açılamaz. İki ayrı köken kullan:

| Pencere | Adres | Rol |
|---|---|---|
| A (normal) | http://localhost:3000 | öğrenciler |
| B (gizli pencere) | http://127.0.0.1:3000 | komisyon / danışman |

Giriş sayfası tek sayfa: solda giriş + **Demo hızlı giriş** (**Komisyon olarak gir** / **Danışman olarak gir**),
sağda **Staj belgeleri** (yönerge + sık sorulan sorular, oturum gerekmez).
Hesaplar elle de girilebilir: `komisyon@ornek.edu.tr`, `danisman@ornek.edu.tr` — parola `demo1234`.
Dosyalar: `backend/data/fake_ek1/`, `backend/data/fake_defter/` (yükleme penceresinde bu klasörleri yer imine ekle).

## 3. Senaryo

### Sahne 1 — Öğrenci kaydı ve temiz başvuru (A)
1. **Kayıt ol**: Ayşe Yılmaz, `ayse@ornek.com`, öğrenci no `202213709001`, parola `demo1234`, KVKK kutusu.
   - Söyle: KVKK onayı zorunlu; öğrenci no `YYYY13709NNN` biçimi denetleniyor.
2. Giriş sonrası **Staj bilgileri** paneli: yapılacaklar, 7 adımlı süreç, önemli tarihler, son bildirimler.
3. **Staj başvurusu yap** → önce kimlik doğrulama: TC `10000000146` (sahte ama algoritmaya uygun), parola `demo1234`
   → **Kimliğimi doğrula**.
   - Söyle: TC yalnız hash olarak saklanır; yanlış TC/parola 403. Doğrulama 15 dk geçerli, tek kullanımlık.
4. Form: dönem `2026-27`, ücretsiz, firma `Örnek Yazılım A.Ş.`, 02.08.2027 – 27.08.2027 → **Başvuruyu oluştur**.
5. EK-1 yükle: `02_gecerli_guncel_surum.pdf` → sistem içi bildirim "Başvurunuz gönderildi" (menüde okunmamış sayısı).
6. Durum **Komisyon incelemesinde**. B'de komisyon başvuruda **EK-1'i denetle** der: hatalı madde yok, 26. madde *belirsiz* kalır: 2027 güz takvimi henüz yayımlanmadı.
   Takvim yayımlanınca **Ayarlar → Yaz stajı dönemleri**'nden güz başlangıcı girilir, madde kesinleşir.
   - Söyle: 18 madde kodla (kural motoru), 7 madde YZ ile (imza, kaşe, form sürümü…).

### Sahne 2 — Hatalı belge, denetim, düzeltme (A → B → A)
1. A'da **çıkış** → yeni öğrenci: Mehmet Demir, `mehmet@ornek.com`, `202213709002`.
2. **Staj başvurusu yap** → TC `10000000214`, parola `demo1234` → form (Sahne 1 ile aynı) → EK-1: `11_yetkili_imza_yok.pdf` → **Komisyon incelemesinde**.
   - Söyle: öğrenci denetim sonucunu görmez, belgeyi komisyon kontrol eder.
3. B'de **Komisyon olarak gir** → **Panel**: inceleme bekleyen / eksik evrak / büroya gönderilecek / defter /
   tamamlanmaya hazır / bekleyen soru sayıları; kart tıklanınca ilgili listeye gider.
   **Başvurular** → arama kutusu (ad, numara, e-posta, firma) → *Karar bekleyen* sekmesi: Mehmet'in satırında "Denetlenmedi".
4. Detay: solda PDF, sağda **EK-1'i denetle** → 20. madde hatalı + gerekçe → **Hatalı maddeleri nota yaz** → **Düzeltme iste**.
5. A'da Mehmet: durum **Düzeltme istendi**, komisyon notu görünür. **Yeni sürüm yükle**: `02_gecerli_guncel_surum.pdf`
   → yeniden **Komisyon incelemesinde**; B'de tekrar **EK-1'i denetle**: hatalı madde kalmaz.
   - Söyle: e-posta/Telegram bildirimi gitti (bkz. Sahne 7).

### Sahne 3 — Komisyon onayı ve staj bürosu (B)
1. Önce **Ayarlar** → büro e-postası `buro@ornek.edu.tr` → **Kaydet**.
2. Ayşe ve Mehmet detayında **Onayla**.
3. **Başvurular** → *Büroya gönderilecek* → **Tümünü seç** → **Seçilenleri büroya gönder (2)**.
4. **Büro gönderimleri** → Excel'i **İndir**, aç: öğrenci no, ad, TC, firma, tarihler, gün sayısı.
5. *Büroda* sekmesi → Ayşe → **Onay belgesi yükle**: `fake_defter/sicil_fisi.pdf` (temsilî imzalı belge) → **Okul onayı verildi**.
   - Söyle: öğrenciye "e-Devlet'ten sigorta girişini kontrol et" hatırlatması gider.

### Sahne 4 — Staj defteri ve YZ özeti (A → B → A)
1. A'da Ayşe girişi → başvuru → **Staj defteri yükle**: `defter_sorunlu.pdf`.
2. B'de Ayşe detayı → defter özeti: 6 sayfa, **3. sayfa boş**, **5. sayfa 4.'nün tekrarı** dikkat notları.
3. 3 ve 5'i işaretle, not "3 boş, 5 tekrar" → **Seçili sayfaları reddet (2)**.
4. A'da Ayşe: "Defterinizde düzeltme istendi" → **Düzeltilmiş sayfaları yükle**: `defter_duzeltme.pdf`.
   Aynı bölümde **Sicil fişi** → **Yükle**: `sicil_fisi.pdf`.
   - Söyle: yalnız 2 sayfa yüklendi; sistem defterin yerine yerleştirip yeni sürüm üretti.

### Sahne 5 — Final ve danışman (B)
1. Ayşe detayı → defter temiz → **Defteri elle onayla** → durum **Defter kabul edildi** (öğrenci artık defteri değiştiremez).
2. **Sicil fişi** → **Aç**: öğrencinin yüklediği fişi göster.
3. **Final onay ve aktar** → durum **Tamamlandı**.
   - Alternatif (toplu): **Başvurular** → *Tamamlanmaya hazır* → kutuları seç → **Seçilenleri onayla ve aktar**;
     sicil fişi eksik olanlar hata nedeniyle listelenir, diğerleri aktarılır.
4. Çıkış → **Danışman olarak gir** → **Tamamlanan stajlar**: Ayşe satırı; dönem seç → Excel.
   - Söyle: danışman başvuru ayrıntısını göremez (rol kısıtı, API 403 döner).

### Sahne 6 — Chatbot (A → B → A)
A'da öğrenci ekranı, sağ alt **Soru sor**:

| Soru | Beklenen |
|---|---|
| Staj kaç iş günü olmalı? | yönergeden yanıt: 20 iş günü |
| 15.07.2027 ile 21.07.2027 arası kaç iş günü? | 4 iş günü (kural motorunun iş günü fonksiyonu) |
| Yarın hava nasıl olacak? | "Bu konu dışı…" |
| Staj yerim yurt dışında olursa vize masrafını kim karşılar? | "komisyona iletildi" |

B'de komisyon → **Öğrenci soruları** (arama kutusu var) → yanıt yaz, **Chatbot bilgi kaynağına ekle** → **Yanıtla ve bildir**.
A'da widget → **Komisyona sorduklarım**: yanıt görünür. Aynı soruyu tekrar sor → artık chatbot yanıtlar.
Çıkış yapınca giriş sayfasındaki **Sık sorulan sorular** listesinde yeni soru da görünür.

### Sahne 7 — Bildirimler (kanıt)
- A'da **Bildirimler** (bildirim merkezi): tüm durum mesajları listede; açılınca okundu sayılır, menüdeki sayı sıfırlanır.
  Komisyonun da kendi **Bildirimler** sayfası var.
- SMTP / Telegram token'ı yokken iletiler dosyaya yazılır; sunumda klasörü aç:
  `backend/demo_data/storage/outbox/*.eml` ve `backend/demo_data/storage/outbox/telegram/*.txt`.

### Sahne 8 — Sistem ayarları (B)
**Ayarlar**: büro e-postası; chatbot kaynakları (yönerge ve SSS metni düzenlenir, chatbot ve giriş sayfası hemen kullanır,
**Varsayılana dön** ile geri alınır); yaz stajı dönemleri (bütünleme bitişi / güz başlangıcı, denetim bu tarihleri kullanır);
kullanıcılar (yeni komisyon üyesi/danışman ekle, rol değiştir).

## 4. Yedek planlar
- Ekran takılırsa: Swagger http://127.0.0.1:8000/docs (sağ üstte **Authorize**).
- Diğer hatalı örnekler (aynı akış, farklı madde): `08_kase_yapistirilmis` (19), `10_ogrenci_imza_yok` (22),
  `12_gun_sayisi_25` (26), `03_ek1a_donem_ici` (0), `09_imza_seffaf_png` (20 → belirsiz, komisyon bakar).
- Baştan almak için: sunucuyu durdur, `demo_data` klasörünü sil, Bölüm 0'daki son iki komutu tekrar çalıştır.
  (PowerShell: Ctrl+C, sonra Hazırlık bloğundaki `Remove-Item` satırından itibaren tekrar.)
- Gerçek Claude ile göstermek istersen: `STAJ_LLM_PROVIDER=fake STAJ_FAKE_DIR=…` kısmını çıkar, `ANTHROPIC_API_KEY` ver
  (ücretli, yavaş; sunumda sahte sağlayıcı önerilir).
