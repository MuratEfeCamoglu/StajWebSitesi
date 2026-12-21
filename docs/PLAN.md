# Dijital Staj Otomasyonu — Ders Projesi Planı

Kaynaklar: ders ses kaydı raporu (NotebookLM, 21.12.2026), `EK-1 Denetim Kuralları` (KDYS.FR.0296, sürüm 1).

**Bağlam:** İleri İnternet Programı ders projesi. Okul sunucusunda / resmî kullanımda **çalışmayacak**.
Sonuç: lokalde çalışan, demo edilebilir prototip. Gerçek kişisel veri yok, **sahte evrakla** test.

---

## 1. Kapsam Kuralları (kapsam kaymasını önlemek için)

1. Her adım tek başına çalışır, testli, commit'li biter. Bitmeden sonraki adıma geçilmez.
2. Adım listesinde olmayan her fikir → **Bölüm 6 "Sonraya"** listesine yazılır, kodlanmaz.
3. Önce en basit çözüm: SQLite, yerel klasör, arka plan işi için FastAPI `BackgroundTasks`. Kuyruk, MinIO, Docker, GPU yok.
4. Gerçek kişisel veri girilmez → KVKK için yalnız rıza kutusu + ekran uyarısı (bulut LLM serbest, sahte veriyle).
5. Her adım sonunda demo senaryosu elle denenir.

## 2. Teknoloji (sade)

| Katman | Seçim |
|---|---|
| Backend | Python 3.12+, FastAPI, SQLModel (SQLAlchemy), **SQLite** |
| Dosyalar | Yerel `storage/` klasörü |
| Arka plan | FastAPI `BackgroundTasks` |
| Frontend | Next.js (App Router) + TypeScript + Tailwind |
| YZ | Bulut VLM API (görsel + metin), yalnız sahte evrak |
| PDF | PyMuPDF (sayfa → görüntü, gömülü resim listesi) |
| Excel | openpyxl |
| Bildirim | E-posta (SMTP, geliştirmede konsola yazdır) + Telegram Bot API |
| Test | pytest |
| Çalıştırma | `uv run` (backend) + `npm run dev` (frontend), lokal |

Bilerek **dışarıda**: Docker, Redis/Celery, MinIO, PostgreSQL/pgvector, yerel GPU modeli, SSO, çok birimli yapı.

## 3. Mimari

```
Next.js (öğrenci / komisyon / danışman ekranları)
        │ REST
FastAPI ──► SQLite
   │    └─► storage/ (PDF'ler)
   ├─► audit/   kural motoru (saf Python, YZ'siz)  ◄── Adım 1
   ├─► llm/     VLM ile alan çıkarımı → kural motoruna veri
   ├─► notify/  e-posta, Telegram
   └─► chat/    yönerge + S-C + takvim ile chatbot
```

Denetim akışı: `PDF → VLM alan çıkarımı (JSON) → kural motoru (kod kuralları) + VLM kuralları → kural bazlı sonuç + gerekçe`.

EK-1 kural tipleri:

| Tip | Kurallar | Adım |
|---|---|---|
| Kuralla karar (kod) | 1–8, 11–18, 21, 26 | 1 |
| Modelle karar (VLM) | 0, 9, 10, 25 | 3 |
| Model + PDF incelemesi | 19, 20, 22 | 3 (basit), ileri analiz "Sonraya" |
| Kaldırılan | 23, 24 | — |

## 4. Adımlar

Her adımın "bitti" tanımı: testler geçer + demo senaryosu çalışır + commit.

### Adım 1 — Kural motoru (YZ'siz, saf Python)
- Ortak doğrulayıcılar: boş değer, E/H, tarih, e-posta, telefon, kaşe istisnası, TC, öğrenci no, ad-soyad.
- İş günü hesabı + akademik takvim + bayramlar (kural 26).
- 18 kod kuralı: `evaluate_all(fields, ctx) -> [RuleResult]`.
- Testler: dokümandaki doğru/yanlış örnekler.
- **Demo:** `pytest` yeşil.

### Adım 2 — Backend iskeleti
- FastAPI + SQLite: kullanıcı (öğrenci / komisyon / danışman, basit giriş), başvuru, belge yükleme, durum geçmişi.
- Elle girilen alanlarla kural motorunu çağıran uç (YZ'siz test için).
- **Demo:** Swagger'dan başvuru oluştur → PDF yükle → kural sonuçları gör.

### Adım 3 — YZ denetimi
- VLM ile EK-1 alan çıkarımı → JSON → kural motoru.
- Kural 0, 9, 10, 25 (model), 19, 20, 22 (model + PyMuPDF ile gömülü resim kontrolü).
- Sahte EK-1 seti (10–15 PDF, dokümandaki hata tipleri) + doğruluk raporu scripti.
- **Demo:** sahte PDF yükle → 25 kural sonucu + gerekçe.

### Adım 4 — Öğrenci arayüzü
- Giriş, KVKK rıza kutusu, başvuru formu, belge yükleme (ücret durumuna göre 2/3 belge), durum zaman çizelgesi, hata listesi, "imzam var" itirazı.
- **Demo:** tarayıcıdan uçtan uca başvuru.

### Adım 5 — Komisyon paneli + staj bürosu
- Başvuru listesi, PDF + kural sonuçları yan yana, onay / düzeltme talebi.
- Toplu seçim → Excel → e-posta (ayarlardan alıcı adresi). Onay belgesi yükleme.
- **Demo:** 3 başvuruyu onayla → Excel e-postası gönder.

### Adım 6 — Bildirimler
- Olay → mesaj şablonları (rapordaki metinler). Kullanıcı kanal seçer: e-posta / Telegram.
- **Demo:** durum değişince Telegram mesajı gelir.

### Adım 7 — Defter, sicil fişi, final aktarım
- Defter PDF yükleme, YZ özeti, sayfa bazlı ret + yeniden yükleme.
- Sicil fişi arşiv yükleme. Final onay → "Aktar" → danışman listesi + Excel.
- **Demo:** staj tamamlandı bildirimi + danışman listesinde görünür.

### Adım 8 — Chatbot
- Sağ alt widget. Kaynak: yönerge + geçmiş S-C + takvim (metin olarak prompt'a; vektör DB yok).
- Tarih soruları → kural motorundaki iş günü fonksiyonu (tool call).
- Konu dışı → "bu konu dışı"; bilinmeyen → komisyona düşer; komisyon düzelt/onayla → öğrenciye bildirim.
- **Demo:** 3 soru: bilinen, konu dışı, bilinmeyen.

## 5. Proje Yönetimi

- Tek dal üzerinde adım adım commit; her adım sonunda PR / tag (`adim-1`, `adim-2`…).
- Her adım başında bu dosyadaki kutular güncellenir.
- Haftalık hedef: Hafta 1 → Adım 1–3, Hafta 2 → Adım 4–6, Hafta 3 → Adım 7–8 + sunum.
- Hoca verisi (yönerge, geçmiş S-C) gelmezse Adım 8 sahte veriyle yapılır.

| Adım | Durum |
|---|---|
| 1 Kural motoru | ✅ |
| 2 Backend iskeleti | ✅ |
| 3 YZ denetimi | ✅ (canlı model doğruluğu henüz ölçülmedi) |
| 4 Öğrenci arayüzü | ✅ |
| 5 Komisyon + büro | ✅ |
| 6 Bildirimler | ✅ |
| 7 Defter + final | ✅ |
| 8 Chatbot | ✅ |

## 6. Sonraya (şimdilik kodlanmayacak)

- Değerlendirme modülü (iki komisyon üyesi bağımsız etiketleme, kappa) — makale için.
- Islak imza / yapıştırılmış kaşe için OpenCV + pHash ileri analizi.
- Aynı imza/kaşe görüntüsünün başka başvurularda tekrarı (gömülü resim hash'i zaten kaydediliyor).
- Taranmış belgede kutu içi görüntü analizi (şu an yalnız modelin kararı).
- Yerel VLM (Ollama/Qwen-VL), KVKK tam uyum, on-prem kurulum.
- PWA, PostgreSQL, kuyruk, çok birim/fakülte desteği, SSO.
- Benzer soru kümeleme, chatbot için vektör arama.
- EK-1A (dönem içi) kuralları, defter denetim kuralları.
- Gerçek Claude defter özetinin ve chatbot yanıtlarının doğruluk ölçümü (şimdilik yalnız sahte sağlayıcıyla test edildi).
- Danışmanı öğrenciye atama (şimdilik tüm danışmanlar ortak listeyi görür).
- Telegram `/start` deep-link ile sohbet kimliğini otomatik eşleme (şimdilik elle giriliyor).

## 7. Açık Konular

- Yönerge ve geçmiş S-C verisi hocadan bekleniyor.
- 2027-28 akademik takvimi yok → 2027 yaz stajı bitiş sınırı denetlenemez (`BELİRSİZ`).
- 28 Ekim yarım gün: iş günü hesabında 0,5 gün sayılıyor (varsayım).
