# Staj Otomasyonu — Hocanın İsterleri

Kaynak: "İnternet Programlama staj uygulaması" ders ses kayıtları (1 ve 2).
Senaryo: Hoca müşteri (staj komisyonu başkanı), öğrenciler yazılım firması. Bütçe 100.000 TL varsayımı.

## 1. Problem
- Bölümde yılda ~200–300 staj başvurusu, bölümde ~400 öğrenci.
- Evraklar elden geliyor, çoğunda hata var → öğrenci firmaya tekrar gidiyor / kargoluyor.
- Staj defterleri (~200 × 20 sayfa = ~4000 sayfa) detaylı okunamıyor.
- Sicil fişleri masada birikiyor, sonradan aranınca bulunamıyor.
- Öğrenciler sürekli "stajım ne oldu?" diye soruyor.
- Hedef: önce bölüm → fakülte → üniversite → ülke geneli (ölçeklenebilir olmalı).

## 2. Genel ilke
- Tüm süreç tek online sistem üzerinden: öğrenci her şeyi sisteme girer, komisyon her şeyi oradan takip eder.
- Evraklar taratılıp yüklenir; orijinal evrak sadece gerekirse istenir.
- Dijital kayıt kalıcı olmalı (sonradan arama/kontrol).
- KVKK'ya uygun saklama ve işleme (açık rıza / "verilerimin işlenmesine onay veriyorum").

## 3. Roller
| Rol | Ne yapar |
|---|---|
| Öğrenci | Başvuru, evrak yükleme, defter yükleme, bildirim alma, chatbot'a soru |
| Staj komisyonu (hoca) | Evrak kontrol/onay/red, toplu gönderim, defter/fiş inceleme, aktarım, chatbot cevaplarını düzeltme |
| Staj bürosu (fakülte) | Onaylı öğrenci listesini (Excel) mail ile alır, SGK girişini yapar |
| Danışman | Aktarılan listeden bakıp OBS'ye not girer |

## 4. İş akışı

### 4.1 Başvuru
1. Staj yönergesi/yönetmeliğine uygun staj (yönerge fakülte/bölüm sayfasında).
2. Öğrenci ad, soyad vb. bilgilerle başvurur, evrak yükler:
   - Ücretsiz staj: staj başvuru evrağı (EK-1) + Excel dosyası.
   - Ücretli staj: + EK-2 formu (toplam 3 evrak).
3. YZ ön denetim (bkz. §5.1). Hata varsa başvuruyu doğrudan kabul etmesin, "şurada imza eksik" desin.
   Öğrenci "imzam tam, sen göremiyorsun" derse yine gönderebilsin, ama kontrol yapılmış olsun.
4. Komisyon evrakları kontrol edip onaylar / reddeder.
5. Öğrenci sonucu hemen görür + bildirim:
   - "Staj evraklarınız doğru olarak onaylanmıştır."
   - "Staj evraklarınızda eksiklikler tespit edilmiştir. Staj başvuru evrağını tekrar yükleyiniz."
6. Öğrenci düzeltip tekrar yükler.

### 4.2 Staj bürosuna toplu gönderim
1. Komisyon onaylı, hatasız bekleyen öğrencileri işaretler (ör. 10–20 kişi).
2. Tek tıkla hepsi tek Excel dosyasında staj bürosuna mail ile gider (tek tek değil).
3. Staj bürosu mail adresi ayarlardan değiştirilebilir; gönderim yöntemi ileride değişebilir.
4. Gönderim sonrası öğrenciye bildirim + web'de görünür durum.
5. Komisyon imzalı/taranmış onay belgesini öğrenciye geri gönderir ("okul onayladı" — firmaya gösterilir).
6. Öğrenci e-Devlet'ten işe giriş bildirgesini kontrol eder, sigorta yapıldıysa staja başlar.

### 4.3 Staj sonrası
1. **Staj defteri:** öğrenci taratıp sisteme yükler.
   - YZ ile özet çıkarılır.
   - Komisyon "bu sayfaları kabul etmiyorum, yeniden yükle" diyebilir.
2. **Staj sicil fişi:** mühürlü zarfta elden gelir; komisyon tarayıp sisteme yükleyebilir (kayıt dursun).
3. Eksiklik varsa geri bildirim → öğrenci yenisini yükler.
4. Komisyon "staj onaylandı" diye işaretler → **Aktar**.
5. Aktar: danışmanların gördüğü online listeye (şu an online Excel) yazılır:
   ad, soyad, numara, başlama tarihi, bitiş tarihi, firma adı.
6. Öğrenciye bildirim: "Staj süreciniz staj komisyonu tarafından tamamlanmıştır. Danışmanınızın not girişi beklenmektedir."
7. Komisyonun işi burada biter; danışman OBS'ye not girer.

## 5. Yapay zeka

### 5.1 Başvuru evrağı denetimi
- Evrakta kontrol edilecek **23–24 madde** var (hoca listesini ayrıca okuyacak). Örnekler:
  - Tarihlerin doğruluğu
  - İmza (ıslak imza şartı?) / kaşe varlığı
  - Telefon numarası, TC kimlik no doğruluğu
  - Yüklenen formun **güncel** staj başvuru formu olması (5 yıllık eski form, LibreOffice'te bozulmuş sayfa vb. yakalanmalı)
  - Elle mi bilgisayarla mı doldurulduğu
- Hatalıysa öğrenciye geri göndersin.

### 5.2 Staj defteri özeti
- Taranmış defterin özeti ve değerlendirmesi.

### 5.3 Sicil fişi değerlendirmesi
- Başvuru + sicil fişi + defter birlikte otomasyon içinde değerlendirilsin.

### 5.4 Model seçimi / KVKK kısıtı
- Ticari işte bulut LLM (Claude, Gemini, ChatGPT) KVKK açısından **yasak** (kişisel veri yurtdışına çıkar).
  - Ders projesinde şimdilik bulut model kullanılabilir.
- Müşteriye sunulacak alternatifler:
  1. **On-prem yerel model** — donanım maliyeti (ör. RTX 5090 24 GB ~400–500 bin TL, bütçeyi aşar); daha küçük GPU yeter mi araştırılmalı.
  2. **Türkiye'deki GPU servisleri** — aylık / kullanım başına ücret.
  3. **Klasik OCR + görüntü işleme** — ucuz ama başarım düşük.
- Bulut model kullanılırsa kullanım bazlı aylık faturalama gerekir.

## 6. Bildirimler
- Kanal kullanıcı tarafından seçilebilir: e-posta, Telegram (WhatsApp da anıldı), sistem içi bildirim çubuğu.
- Mobil uygulama ya da PWA olabilir (tercih bize kalmış).
- Her durum değişiminde öğrenciye bildirim.

## 7. Staj chatbot'u (soru-cevap)
- Ekranın **sağ altında** duran chat.
- Kaynaklar: staj yönergeleri, bölüm sayfasındaki kurallar, daha önce sorulmuş sorular ve komisyonun cevapları
  (hoca önümüzdeki hafta paylaşacak).
- **Akademik takvimi takip etmeli:** resmi tatiller + takvime göre öğrencinin staj yapabileceği tarihleri doğru hesaplamalı (tarih uydurmamalı).
- Sadece staj konuları; konu dışı (ör. e-posta sorunları) → "bu konu dışı" deyip kapatsın.
- Uydurma yapmamalı; cevabı yoksa söylesin.
- Yeni / cevaplanamayan soru → komisyona bildirim düşer → komisyon cevaplar → öğrenciye "sorunuz cevaplanmıştır" bildirimi.
- Komisyon chatbot cevaplarını sonradan inceler:
  - Doğruysa tikler → öğrenciye "size verilen yanıt doğrudur" bildirimi.
  - Yanlışsa düzeltir; düzeltme sonraki benzer sorularda kullanılır.
- Benzer soruları gruplamalı (aynı dönem 5 benzer soruyu tek tek cevaplamak zor).

## 8. Yöntem / proje süreci (hocanın anlattığı)
1. Toplantı başında not: tarih, kiminle, konu (sonradan YZ çıktıları karışmasın diye).
2. Talebi anla → değerlendir.
3. **Proof of concept:** gizlilik sözleşmesi (NDA) sonrası 8–10 örnek evrak iste (özellikle zor okunan, kaşesi belirsiz, eksik olanlar); 3–5 defter, 3–5 sicil fişi. Ön çalışma ile çözülebilirliği test et, sonra işe gir/girme kararı.
4. Müşteriyi yönlendir, onun istediğinden daha iyi alternatifler sun (ör. "defter fotoğrafı çekilsin" yerine "öğrenci taratıp yüklesin").

## 9. Ödev / teslim
- Bu hafta + önümüzdeki hafta sistemi geliştir, **YZ kısımları dahil**.
- Sahte staj evrakları hazırlanabilir (gerçek formlar bölüm sayfasında).
- Önümüzdeki hafta: kullanılan teknolojiler belirlenecek ("nedir, nerede kullanılır") → konusu belli bir sınav yapılacak.
- Hoca paylaşacak: geçmiş soru-cevaplar + staj yönergeleri (chatbot kaynağı), 24 maddelik kontrol listesi.

## 10. Kapsam dışı / sadece tartışma
- e-Devlet entegrasyonu, firma doğrulama (sanayi gazetesi, SGK hizmet dökümü, diploma) — hocanın ideal sistem görüşü, isterde değil.

## 11. Mevcut koda göre eksikler (Adım 1–8 sonrası)
Karşılanmış: başvuru + EK-1/EK-2/Excel, 25 maddelik YZ ön denetimi + "imzam ıslak" itirazı, komisyon onay/düzeltme,
toplu Excel ile büroya mail (adres ayarlardan), onay belgesi, defter özeti + sayfa reddi, sicil fişi arşivi,
final aktarım + danışman listesi, e-posta/Telegram bildirimi, sağ altta chatbot (konu dışı, iş günü aracı, bilinmeyen → komisyon).

| # | Eksik | İster | Kod durumu | Öncelik |
|---|---|---|---|---|
| 1 | ~~Chatbot'un **kendi verdiği** yanıtları komisyon inceleyemiyor~~ | §7 | **Yapıldı:** bot yanıtları `ChatQuestion(bot=True)` olarak kaydediliyor; komisyon → "Chatbot yanıtları" sekmesi (`GET /chat/sorular?durum=inceleme`) | — |
| 2 | ~~"Yanıt doğrudur" onayı + bildirimi yok~~ | §7 | **Yapıldı:** `POST /chat/sorular/{id}/onayla` → öğrenciye "Size verilen yanıt doğrudur"; yanlışsa düzelt (+bilgi kaynağına ekle) → "Sorunuzun yanıtı düzeltildi" | — |
| 3 | ~~Yeni soru gelince komisyona bildirim yok~~ | §7 | **Yapıldı:** yanıtlanamayan soru tüm komisyon üyelerine `CHAT_SORU` bildirimi | — |
| 4 | Benzer soruları gruplama yok | §7: aynı dönem 5 benzer soruyu tek tek cevaplamak zor | kuyruk düz liste | Orta |
| 5 | ~~Akademik takvim kodda sabit~~ | §7: "akademik takvimi takip etsin", kurallar değişince | **Yapıldı:** Ayarlar → Yaz stajı dönemleri (`/ayarlar/donemler`); varsayılan `audit/calendar.py`, komisyonun girdiği tarihler üstüne yazar | — |
| 6 | Sistem içi bildirim çubuğu kısmen / PWA yok | §6: bildirim çubuğu, mobil/PWA | **Kısmen:** bildirim merkezi + menüde okunmamış sayacı (öğrenci ve komisyon); manifest/service worker yok | Düşük |
| 7 | Sicil fişi YZ ile değerlendirilmiyor | §5.3: başvuru + fiş + defter birlikte değerlendirme | fiş yalnız arşive ekleniyor | Düşük |
| 8 | Yerel / on-prem model sağlayıcısı yok | §5.4: ticari kullanımda bulut LLM KVKK'ya aykırı | `STAJ_LLM_PROVIDER` yalnız `claude` / `gemini` / `fake` | Düşük (ders için bulut serbest), sunumda alternatif olarak anlatılmalı |
| 9 | Hocanın gerçek kaynakları yok | §9: 24 maddelik liste, geçmiş S-C, gerçek yönerge | Kısmen giderildi: `yonerge.md`/`sss.md` ceng.balikesir.edu.tr/staj belgelerinden yazıldı, asıllar `backend/data/kaynak/`. Hocanın 24 maddelik listesi hâlâ yok | Hoca paylaşınca |

## 12. Gereksinim belgesine uyum (`docs/GEREKSINIMLER.md`)
Belge ders ses kayıtlarından çıkarıldı. Bölüm → karşılayan ekran / uç nokta:

| Bölüm | Karşılık |
|---|---|
| 3.1 Giriş | `/giris` tek sayfa, rol bazlı yönlendirme |
| 3.2 Öğrenci ana sayfası | `/basvurular` "Staj bilgileri": yapılacaklar, 7 adımlı süreç, firma/tarih/evrak/sigorta/defter/sicil/tamamlama durumu, önemli tarihler, son bildirimler (`GET /panel/ogrenci`) |
| 3.3 Başvuru + kimlik doğrulama | `/basvurular/yeni`: önce parola + TC (`POST /auth/kimlik-dogrula`, TC yalnız hash), sonra form (dönem, ücretli, firma, başlama, bitiş) |
| 3.4 Durum ve geri bildirim | başvuru detayı: durum, eksik belge, komisyon notu, madde madde denetim, yeni sürüm yükleme |
| 3.5 Yetkili paneli | `/komisyon`: bekleyen inceleme, eksik evrak, büroya gönderilecek, okul onayı bekleyen, defter, tamamlanmaya hazır, chatbot kuyruğu (`GET /panel/komisyon`) |
| 3.6 İnceleme + YZ kontrol | `/komisyon/[id]`: PDF yanında 25 madde, itirazlar, onay/düzeltme; listede arama (`?q=`) |
| 3.7 Toplu büro gönderimi | *Büroya gönderilecek* sekmesi → Excel + e-posta, **Büro gönderimleri** arşivi |
| 3.8 Defter | yükleme, YZ özeti, sayfa reddi + kısmi yeniden yükleme, **Defteri kabul et** (`DEFTER_KABUL_EDILDI`) |
| 3.9 Sicil fişi arşivi | öğrenci kaydına bağlı sürümlü belge; öğrenci yükler, komisyon kontrol eder |
| 3.10 Tamamlama + aktarım | tekli **Final onay ve aktar** ya da *Tamamlanmaya hazır* sekmesinde toplu (`POST /transfers/batch`); danışman listesi + Excel |
| 3.11–3.12 Chatbot + moderasyon | sağ alt widget; **Öğrenci soruları**: yanıtla, bot yanıtını onayla/düzelt, bilgi kaynağına ekle, arama |
| 3.13 Bildirimler | bildirim merkezi (sistem içi + e-posta/Telegram kaydı), okunmamış sayacı, okundu işareti |
| 3.14 Ayarlar | büro e-postası, chatbot kaynakları (yönerge/SSS), staj dönemleri, kullanıcı/rol yönetimi |
| 9. Kabul kriterleri | `backend/tests/` (179 test; `test_gereksinimler.py` yeni ekranları kapsar) |

Kalan: benzer soruları gruplama (#4), sicil fişi YZ değerlendirmesi (#7), yerel model (#8), PWA (#6).
