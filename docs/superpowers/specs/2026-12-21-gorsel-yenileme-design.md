# Görsel yenileme — kısa tasarım

**Amaç:** Ders projesi sunumunda arayüz "gerçek bir üniversite sistemi" gibi, daha profesyonel görünsün. İşlev, metin ve sayfa yapısı değişmez; yalnız görünüm.

**Hedefler**
- Lacivert ana renk (`brand` teması) + net durum renkleri (yeşil / kırmızı / amber).
- Türkçe karakter destekli font (`next/font`, Plus Jakarta Sans, latin-ext).
- Ana sayfa: renkli giriş alanı, numaralı zaman çizelgesi, belirgin tarih kutusu.
- Giriş: iki sütun (solda tanıtım, sağda form).
- Paneller: logo işareti + rol etiketi, kartlarda hafif gölge, tablo satırlarında ayraç ve hover.
- Buton / kart / form stilleri tek yerde.

**Hedef dışı:** yeni sayfa, metin değişikliği, karanlık tema, animasyon kütüphanesi.
**Başarısızlık sayılır:** erişilebilirlik kaybı (kontrast, klavye odağı), kırılan akış.

**Yaklaşımlar**
1. *Seçilen:* Tailwind v4 `@theme` ile `brand` renk ölçeği + `globals.css` içinde ortak bileşen sınıfları; sıcak gri (`stone`) yerine lacivertle uyumlu soğuk gri (`slate`). Bağımlılık eklenmez.
2. shadcn/ui gibi bir bileşen kütüphanesi: daha cilalı ama her sayfayı yeniden yazmayı ve bağımlılık eklemeyi gerektirir; kapsam için fazla.
3. Yalnız renk değişkenlerini değiştirmek: en ucuz ama ana sayfa/giriş düzeni sunumda aynı kalır.

**Yapımcıya kalan:** tam renk tonları, gölge/yuvarlaklık değerleri, tablo ayrıntıları.
