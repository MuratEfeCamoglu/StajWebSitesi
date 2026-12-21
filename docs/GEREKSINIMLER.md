# Üniversite Staj Yönetim Sistemi — Gereksinimler

## 1. Proje Amacı

Üniversite öğrencilerinin staj başvurularını, staj evraklarını ve staj süreçlerini dijital ortamdan yönetmek; staj bürosu/komisyonunun başvuruları kontrol etmesini, öğrencilere geri bildirim vermesini ve kayıtları merkezi olarak takip etmesini sağlamak.

Sistem ayrıca:
- Staj başvuru evraklarını kontrol etmeyi,
- Staj defterlerini dijital olarak alıp özetlemeyi,
- Staj sicil fişlerini dijital arşivde tutmayı,
- Staj bürosuna toplu öğrenci verisi göndermeyi,
- Staj hakkında kaynaklara dayalı chatbot sunmayı,
- Süreç boyunca öğrenciye bildirim göndermeyi
hedefler.

## 2. Kullanıcı Rolleri

### Öğrenci
- Staj başvurusu oluşturur ve gerekli belgeleri yükler.
- Başvuru durumunu ve hata/eksiklik açıklamalarını görüntüler.
- Eksik veya hatalı belgeleri yeniden yükler.
- Staj defterini tarayıp sisteme yükler.
- Staj süreciyle ilgili chatbot üzerinden soru sorar.
- Bildirimlerini görüntüler.

### Staj Bürosu / Staj Komisyonu Yetkilisi
- Başvuruları listeler, inceler ve onaylar veya düzeltmeye gönderir.
- Yapay zekâ belge kontrol sonuçlarını değerlendirir.
- Onaylanmış başvuruları seçerek toplu şekilde staj bürosuna e-posta gönderir.
- Staj defterlerini inceler, özetlerini görüntüler ve yeniden yükleme talep eder.
- Staj sicil fişlerini yükler/arşivler.
- Stajı tamamlanan öğrencileri işaretler ve verileri aktarır.
- Chatbot cevaplarını kontrol eder, düzeltir ve onaylar.
- Cevaplanamayan sorular için bildirim alır ve öğrenciye yanıt verir.
- Sistem ayarlarını yönetir.

### Danışman
- Aktarılan staj kayıtlarını görüntüler.
- Öğrenci bilgileri ve staj tarihlerini inceleyebilir.
- OBS üzerinden not girişi yapacağı öğrencileri takip eder. (Not girişi sistemin kapsamına alınacaksa ayrıca kararlaştırılmalıdır.)

## 3. Sayfalar ve İçerikleri

## 3.1 Giriş / Kimlik Doğrulama
- Kullanıcı girişi.
- Kullanıcı rolüne göre ilgili panele yönlendirme.
- Yetkisiz erişimi engelleme.
- (Kayıtta giriş yöntemi kesin belirtilmemiştir; teknoloji ve kimlik doğrulama yöntemi proje kararıdır.)

## 3.2 Staj Bilgileri — Öğrenci Ana Sayfası

Öğrenci sisteme giriş yaptığında ilk olarak bu sayfa açılır. Bu ekran yalnızca staj başvurusu için değil, öğrencinin stajıyla ilgili bütün önemli bilgileri tek yerde görebileceği merkezi bir bilgilendirme ve takip ekranıdır.

Sayfada bulunması gerekenler:
- Öğrencinin mevcut staj durumu ve süreç özeti.
- Staj başvurusu bilgileri: firma, staj türü, başlangıç/bitiş tarihleri ve başvuru durumu.
- Başvuru evraklarının durumları; eksik veya hatalı belge açıklamaları.
- Staj bürosu/komisyon onayı ve gönderim durumu.
- Sigorta ve staj başlangıcıyla ilgili önemli bilgiler (sistemde mevcut olduğu ölçüde).
- Staj defteri yükleme, inceleme, geri bildirim ve onay durumu.
- Staj sicil fişinin teslim/arşiv durumu.
- Stajın tamamlanma ve danışman not girişi aşamasının durumu.
- Önemli tarihler, yapılması gereken işlemler ve son bildirimler.
- Staj chatbotuna erişim.
- Staj başvurusu yapmaya yönlendiren ayrı bir buton.

Bu sayfa süreç boyunca güncel durumları gösterir; başvuru formunun kendisi değildir.

## 3.3 Staj Başvurusu ve Öğrenci Kimlik Doğrulama
- Öğrenci ana sayfadaki **“Staj Başvurusu Yap”** seçeneğine tıklar.
- Başvuru formuna geçmeden önce öğrencinin kimliği doğrulanır.
- Kimlik doğrulaması başarılı olduğunda başvuru formu açılır.
- Doğrulama başarısızsa başvuru formuna erişim verilmez ve kullanıcıya uygun uyarı gösterilir.
- Öğrenci bilgileri.
- Firma ve staj bilgileri.
- Staj başlangıç/bitiş tarihleri.
- Gerekli staj başvuru evraklarının yüklenmesi.
- Ücretli staj durumuna göre Ek-2 formu gibi ek evrakların alınması.
- Gerekli Excel dosyasının doldurulması/yüklenmesi.
- Başvuru gönderme ve yeniden başvuru imkânı.
- Başvuru yönergeye uygun olmalıdır.

> Ücret alıp almama durumuna göre istenen evrak sayısı değişmektedir. Kesin evrak listesi fakülte/bölüm yönergesinden tanımlanmalıdır.

## 3.4 Başvuru Durumu ve Evrak Geri Bildirim Sayfası
- Başvurunun durumu: Taslak, gönderildi, incelemede, eksik/hatalı, yeniden gönderim bekleniyor, onaylandı, staj bürosuna gönderildi gibi durumlar.
- Her belge için hata/eksiklik açıklaması.
- Yetkili tarafından verilen geri bildirim.
- Düzeltilmiş evrakı tekrar yükleme.
- Onaylanan başvuru belgesini görüntüleme/indirme (imzalı tarama gerekiyorsa).

## 3.5 Yetkili Paneli / Dashboard
- Başvuru sayıları ve durumları.
- Bekleyen incelemeler.
- Eksik evraklı başvurular.
- Onaylanmış ve staj bürosuna gönderilmeyi bekleyen öğrenciler.
- Staj defteri incelemesi bekleyenler.
- Cevap bekleyen chatbot soruları.
- Süreçlerin filtrelenmesi ve aranması.

## 3.6 Başvuru İnceleme ve Yapay Zekâ Belge Kontrol Sayfası
- Öğrenci başvurularını ve yüklenen belgeleri görüntüleme.
- Yapay zekâ kontrol sonucu ve madde bazlı kontrol listesi.
- Tarihlerin doğruluğu ve tutarlılığı.
- İmza/kaşe gibi alanların mevcut olup olmadığının kontrolü.
- Telefon numarası ve diğer gerekli alanların kontrolü.
- Belgenin güncel ve doğru form olup olmadığının kontrolü.
- Belge düzeni/okunabilirliği ve eksik alanların kontrolü.
- Yetkilinin AI sonucunu kabul etmesi, düzeltmesi veya manuel değerlendirmesi.
- Başvuruyu onaylama ya da eksikliklerle öğrenciye geri gönderme.

> Kayıtta başvuru belgesinde yaklaşık 23–24 kontrol maddesi olduğu belirtilmiştir; maddelerin tam listesi ayrıca temin edilmelidir. Yapay zekâ nihai kararı otomatik vermek zorunda değildir; yetkili incelemesi desteklenmelidir.

## 3.7 Onaylı Başvurular / Toplu Staj Bürosu Gönderimi
- Onaylanmış ve hatasız başvuruları listeleme.
- Birden fazla öğrenciyi seçebilme.
- Seçilen öğrencilerin verilerini tek Excel dosyasında birleştirme.
- Toplu e-posta gönderimi.
- E-posta alıcısının ayarlardan değiştirilebilmesi.
- Gönderim durumu ve geçmişini görüntüleme.
- Staj bürosuna gönderim sonrası öğrenci durumunu güncelleme.

## 3.8 Staj Defteri Yükleme ve İnceleme
### Öğrenci tarafı
- Staj defterini taranmış dosya olarak yükleme.
- Yüklenen dosyayı görüntüleme.
- Geri gönderildiğinde yeni sürüm yükleme.

### Yetkili tarafı
- Staj defterlerini listeleme ve görüntüleme.
- Yapay zekâ ile defter özeti oluşturma.
- Defterin inceleme durumunu yönetme.
- Eksik/hatalı sayfalar için geri bildirim verme.
- Yeniden yükleme talep etme.
- Staj defterini kabul etme.

## 3.9 Staj Sicil Fişi Arşiv Sayfası
- Yetkilinin staj sicil fişini taranmış dosya olarak sisteme yüklemesi.
- Öğrenci kaydıyla ilişkilendirme.
- Dosyayı arşivde saklama ve gerektiğinde görüntüleme.
- (Kayıtta sicil fişinin mühürlü zarfla elden teslim edilmesi gerekliliği belirtilmiştir; dijital yükleme arşiv amaçlıdır.)

## 3.10 Stajı Tamamlama ve Veri Aktarım Sayfası
- Staj defteri ve sicil fişi incelemelerinin durumunu görüntüleme.
- Yetkilinin stajı onaylayıp tamamlandı olarak işaretlemesi.
- Onaylanan öğrencileri seçerek aktarım yapma.
- Online Excel dosyasına öğrenci adı, soyadı, numarası, staj başlangıç/bitiş tarihi ve firma bilgisini aktarma.
- Öğrenciye “staj bürosu süreci tamamlandı, danışman not girişi bekleniyor” bildirimi gönderme.

## 3.11 Staj Chatbot Sayfası
- Öğrencinin stajla ilgili soru sorabileceği sohbet arayüzü.
- Yanıtları staj yönergesi, bölüm/fakülte kuralları, akademik takvim ve geçmişte onaylanmış soru-cevap kayıtlarına dayandırma.
- Yalnızca staj konusundaki soruları cevaplama.
- Konu dışı soruları uygun şekilde reddetme/yönlendirme.
- Kaynakta bulunmayan bilgiyi uydurmama; cevap verilemiyorsa yetkiliye iletme.
- Akademik takvim ve resmi tatillere göre staj yapılabilecek tarihleri hesaplama.
- Aynı/benzer sorular için geçmiş onaylı cevaplardan yararlanma.

## 3.12 Chatbot Yönetimi / Soru-Cevap Moderasyonu
- Öğrencilerin sorduğu soruları ve sistem cevaplarını listeleme.
- Cevapları düzenleme ve onaylama.
- Onaylı cevabı öğrenciye bildirme.
- Cevaplanamayan soruları yetkili kuyruğunda gösterme.
- Yetkilinin cevap yazması ve öğrenciye bildirmesi.
- Benzer soruların tekrar tekrar cevaplanmasını azaltacak geçmiş soru-cevap araması.

## 3.13 Bildirimler
- Sistem içi bildirim merkezi.
- E-posta ve/veya Telegram üzerinden bildirim.
- Başvuru gönderildi, evrak eksik, başvuru onaylandı, staj bürosuna gönderildi, defter yeniden yüklensin, staj tamamlandı, chatbot yanıtlandı gibi olaylar.
- Bildirim tercihleri ve kanal yapılandırması (gerektiğinde).

## 3.14 Ayarlar
- Staj bürosu e-posta adresi.
- Bildirim kanalı ayarları.
- Chatbot kaynaklarının yönetimi (yönerge, akademik takvim, soru-cevap kayıtları).
- Dönem ve staj tarihleriyle ilgili yapılandırmalar.
- Kullanıcı/rol yönetimi (yetkili rolü kapsamındaysa).

## 4. Temel İş Akışları

### 4.1 Staj Başvurusu
1. Öğrenci sisteme giriş yapar ve **Staj Bilgileri** ana sayfasını görür.
2. Öğrenci “Staj Başvurusu Yap” seçeneğine tıklar.
3. Başvuru formu açılmadan önce öğrencinin kimliği doğrulanır.
4. Kimlik doğrulaması başarılı olursa öğrenci formu doldurur ve gerekli belgeleri yükler.
3. Başvuruyu gönderir.
4. Sistem/AI belgeleri kontrol eder.
5. Yetkili sonuçları inceler.
6. Eksik varsa öğrenciye açıklama ile geri gönderilir.
7. Öğrenci düzeltip tekrar yükler.
8. Başvuru onaylanır.
9. Onaylı başvurular toplu olarak Excel'e hazırlanır ve staj bürosuna e-posta gönderilir.
10. Öğrenciye süreç bildirimi gönderilir.

### 4.2 Staj Sonrası
1. Öğrenci staj defterini tarayıp yükler.
2. Yetkili defteri görüntüler ve AI özetini inceler.
3. Eksik varsa yeniden yükleme talep eder.
4. Yetkili staj defterini onaylar.
5. Staj sicil fişi yetkili tarafından arşive yüklenir.
6. Yetkili stajı tamamlandı olarak işaretler.
7. Kayıtlar online Excel'e aktarılır.
8. Öğrenciye danışman not girişi beklediği bilgisi gönderilir.

### 4.3 Chatbot Soru-Cevap
1. Öğrenci staj hakkında soru sorar.
2. Sistem yönerge, akademik takvim ve onaylı geçmiş cevaplardan bilgi arar.
3. Kaynaklı yanıt üretir.
4. Yanıt yetkili tarafından daha sonra kontrol edilebilir.
5. Yanıtlanamayan soru yetkiliye bildirilir.
6. Yetkili cevap verir; öğrenci bilgilendirilir.

## 5. Fonksiyonel Gereksinimler

- FR-01: Rol bazlı erişim kontrolü.
- FR-02: Öğrenci, stajla ilgili önemli bilgileri merkezi Staj Bilgileri ana sayfasında görüntüleyebilmelidir.
- FR-04: Öğrenci staj başvurusu başlatmadan önce kimlik doğrulamasından geçmeli; doğrulama başarılıysa başvuru oluşturup evrak yükleyebilmelidir.
- FR-04: Başvuru ve belge durumları takip edilebilmelidir.
- FR-05: Yetkili başvuruları inceleyip onaylayabilmeli veya düzeltmeye gönderebilmelidir.
- FR-06: AI belge kontrolü, tanımlanmış kontrol maddelerine göre sonuç üretmelidir.
- FR-07: Öğrenci eksik/hatalı belgeyi yeniden yükleyebilmelidir.
- FR-08: Onaylı öğrenciler toplu seçilebilmelidir.
- FR-09: Seçilen başvurular Excel dosyasına aktarılabilmeli ve toplu e-posta gönderilebilmelidir.
- FR-10: Staj defteri yüklenebilmelidir.
- FR-11: Staj defterinin AI özeti oluşturulabilmelidir.
- FR-12: Yetkili staj defterini kabul edebilmeli veya yeniden yükleme isteyebilmelidir.
- FR-13: Staj sicil fişi dijital arşivde saklanabilmelidir.
- FR-14: Staj tamamlanma bilgisi Excel'e aktarılabilmelidir.
- FR-15: Chatbot yalnızca staj alanında yanıt vermelidir.
- FR-16: Chatbot yanıtları tanımlı kaynaklara ve onaylı geçmiş cevaplara dayanmalıdır.
- FR-17: Cevaplanamayan chatbot soruları yetkiliye iletilmelidir.
- FR-18: Yetkili chatbot cevaplarını kontrol edip düzenleyebilmelidir.
- FR-19: Öğrenciye sistem içi/e-posta/Telegram bildirimi gönderilebilmelidir.
- FR-20: E-posta gönderim adresi/alıcısı ayarlanabilmelidir.
- FR-21: Akademik takvim ve resmi tatiller staj tarih hesaplamalarında dikkate alınmalıdır.
- FR-22: Evraklar öğrenci, dönem ve süreçle ilişkilendirilerek arşivlenmelidir.
- FR-23: Başvuru ve işlem geçmişi takip edilebilmelidir.

## 6. Fonksiyonel Olmayan Gereksinimler

### Güvenlik ve KVKK
- Kişisel ve firma verileri güvenli biçimde saklanmalıdır.
- Yetkisiz kullanıcılar belge ve kayıtlara erişememelidir.
- Veri işleme ve saklama süreçleri KVKK gereklilikleriyle uyumlu tasarlanmalıdır.
- Örnek/gerçek belgelerin AI veya üçüncü taraf servislerde işlenmesi için gerekli izin ve hukuki koşullar değerlendirilmelidir.
- Gizlilik, erişim kontrolü, kayıt tutma ve veri silme politikaları tanımlanmalıdır.
- Bulut tabanlı AI servislerinin kullanımı, veri aktarımı ve maliyeti ayrıca değerlendirilmelidir.

### Yapay Zekâ ve Altyapı
- AI işlemleri için seçenekler: yerel/on-prem model, Türkiye'de GPU hizmeti, OCR/görüntü işleme temelli daha düşük maliyetli çözüm.
- Model ve altyapı seçimi gerçek örnek belgeler üzerinde PoC (Proof of Concept) ile test edilmelidir.
- AI sonuçları hata ihtimali içerdiğinden yetkili incelemesi desteklenmelidir.
- AI kaynağı olmayan tarihsel veya mevzuat bilgilerini uydurmamalıdır.

### Kullanılabilirlik
- Arayüz öğrenci ve yetkili için anlaşılır olmalıdır.
- Başvuru durumları açık şekilde gösterilmelidir.
- Dosya yükleme ve geri bildirim akışları kolay kullanılmalıdır.
- Toplu işlem ve arama/filtreleme desteklenmelidir.

### Arşiv ve İzlenebilirlik
- Belgeler ilgili öğrenci ve dönemle eşleştirilmelidir.
- Onay, geri gönderme, yükleme, aktarım ve bildirim işlemleri kayıt altına alınmalıdır.
- Eski kayıtlara sonradan erişilebilmelidir.

## 7. Proje Kapsamında Belirlenmesi Gerekenler

Aşağıdaki noktalar ders kaydında kesin teknoloji/uygulama kararı olarak belirtilmemiştir:
- Frontend, backend ve veritabanı teknolojileri.
- Kimlik doğrulama yöntemi.
- AI modeli ve çalıştırılacağı altyapı.
- OCR teknolojisi.
- E-posta ve Telegram entegrasyonlarının ayrıntıları.
- Dosya türleri, boyut sınırları ve saklama süresi.
- Kesin evrak listesi ve başvuru kontrol maddelerinin 23–24 maddelik tam içeriği.
- Akademik takvim verisinin sisteme nasıl alınacağı/güncelleneceği.
- Excel dosyasının kesin şablonu.
- Danışman rolünün sistem içindeki yetkileri.
- Projenin MVP kapsamı ve geliştirme takvimi.

## 8. MVP İçin Önerilen Öncelik

### Öncelik 1 — Temel Sistem
- Giriş ve rol yönetimi.
- Öğrenci paneli.
- Staj başvuru formu ve dosya yükleme.
- Yetkili paneli, başvuru listesi ve inceleme.
- Başvuru durumları ve geri bildirim.
- Sistem içi bildirimler.

### Öncelik 2 — Süreç ve Arşiv
- Toplu onaylı başvuru seçimi.
- Excel oluşturma ve e-posta gönderimi.
- Staj defteri yükleme ve inceleme.
- Staj sicil fişi arşivi.
- Staj tamamlama ve Excel'e aktarım.

### Öncelik 3 — Yapay Zekâ Özellikleri
- Başvuru evrakı kontrolü.
- Staj defteri özeti.
- Kaynak temelli chatbot.
- Chatbot cevap yönetimi ve yetkili bildirim kuyruğu.
- Telegram bildirimi (e-posta/sistem içi bildirimlerden sonra).

## 9. Kabul Kriterleri

- Öğrenci başvuru oluşturup gerekli belgeleri yükleyebilmeli.
- Yetkili başvuruyu inceleyip onaylayabilmeli veya açıklamayla geri gönderebilmeli.
- Öğrenci eksik belgeyi yenileyip tekrar gönderebilmeli.
- Onaylı öğrenciler toplu seçilip Excel dosyası hazırlanabilmeli.
- Staj defteri yüklenip yetkili tarafından kabul edilebilmeli veya geri gönderilebilmeli.
- Sicil fişi öğrenci kaydına bağlı olarak arşivlenebilmeli.
- Staj tamamlandı bilgisi aktarılabilmeli.
- Chatbot kaynakta bulunmayan soruda uydurma cevap vermemeli ve yetkiliye iletebilmeli.
- Öğrenci süreç değişikliklerini bildirim alanında görebilmeli.
- Kullanıcılar yalnızca yetkili oldukları verilere erişebilmeli.

## 10. Kaynak

Bu gereksinim dokümanı, “İnternet Programlama staj uygulaması 1.m4a” ve “İnternet Programlama staj uygulaması 2.m4a” ses kayıtlarının transkriptine dayanılarak hazırlanmıştır.
