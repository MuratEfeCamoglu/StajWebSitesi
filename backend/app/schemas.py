"""API giriş/çıkış şemaları."""

from __future__ import annotations

from datetime import date, datetime

from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field

from .models import AppStatus, DocType, Role


class RegisterIn(BaseModel):
    email: str = Field(examples=["ogrenci@ornek.com"])
    password: str = Field(min_length=6)
    ad_soyad: str
    ogrenci_no: str
    kvkk_onay: bool = Field(description="'Bu verilerin işlenmesine onay veriyorum' kutusu")


class LoginIn(BaseModel):
    email: str
    password: str


class TokenOut(BaseModel):
    token: str
    role: Role


class UserOut(BaseModel):
    id: int
    email: str
    ad_soyad: str
    role: Role
    ogrenci_no: str | None


class KimlikIn(BaseModel):
    """Başvuru formundan önce kimlik doğrulaması: parola + TC kimlik no."""
    password: str
    tc_kimlik_no: str = Field(examples=["10000000146"])


class KimlikOut(BaseModel):
    dogrulama: str = Field(description="POST /applications gövdesinde gönderilir; tek kullanımlık")
    gecerlilik_dk: int


class ApplicationIn(BaseModel):
    donem: str = Field(examples=["2026-27"])
    ucretli: bool
    firma_adi: str = Field(min_length=2, max_length=200, examples=["Örnek Yazılım A.Ş."])
    baslama_tarihi: date
    bitis_tarihi: date
    dogrulama: str = Field(description="POST /auth/kimlik-dogrula yanıtındaki kod")


class FormVerisi(BaseModel):
    """EK-1 + (ücretliyse) EK-2 ve EK-3 için tek form. Ad, öğrenci no ve e-posta hesaptan gelir."""

    model_config = ConfigDict(str_strip_whitespace=True)

    uyruk: str = Field(default="T.C.", min_length=2, max_length=40)
    dogum_tarihi: date
    telefon: str = Field(max_length=25)
    onceki_stajlar: str = Field(default="", max_length=80)
    firma_adi: str = Field(min_length=2, max_length=120)
    faaliyet_alani: str = Field(min_length=2, max_length=80)
    firma_telefon: str = Field(max_length=40)
    firma_faks: str = Field(default="", max_length=25)
    firma_eposta: str = Field(max_length=80)
    calisan_sayisi: int = Field(ge=1, le=1_000_000)
    muhendis_sayisi: int = Field(ge=1, le=100_000)
    muhendis_alani: str = Field(min_length=2, max_length=60)
    yurt_disi: bool = False
    cumartesi: bool = False
    baslama_tarihi: date
    bitis_tarihi: date
    staj_turu: str = Field(min_length=2, max_length=60)
    staj_gun_sayisi: int = Field(default=20, ge=1, le=60)
    yetkili_ad_soyad: str = Field(max_length=80)
    yetkili_unvan: str = Field(min_length=2, max_length=80)
    yetkili_eposta: str = Field(max_length=80)
    yetkili_telefon: str = Field(max_length=40)
    onay_tarihi: date
    # Yalnız ücretli stajda (EK-2 / EK-3)
    vergi_no: str = Field(default="", max_length=11)
    sgk_no: str = Field(default="", max_length=40)   # boşsa firma elle yazar
    vergi_dairesi: str = Field(default="", max_length=60)
    firma_adresi: str = Field(default="", max_length=160)
    banka: str = Field(default="", max_length=60)
    iban: str = Field(default="", max_length=40)
    ucret: float | None = Field(default=None, gt=0, le=10_000_000)


class FormIn(FormVerisi):
    tc_kimlik_no: str = Field(max_length=20)


class FormOut(BaseModel):
    kayitli: bool
    veri: dict[str, Any] = Field(description="Kayıtlı bilgiler; kayıt yoksa başvurudan bilinenler")


class FormPdfIn(BaseModel):
    tc_kimlik_no: str = Field(max_length=20)


class DocumentOut(BaseModel):
    id: int
    doc_type: DocType
    version: int
    original_name: str
    size: int
    sha256: str
    uploaded_at: datetime


class HistoryOut(BaseModel):
    old_status: AppStatus | None
    new_status: AppStatus
    actor_id: int
    note: str
    created_at: datetime


class RuleResultOut(BaseModel):
    rule_no: int
    title: str
    verdict: str
    reason: str


class AuditRunOut(BaseModel):
    id: int
    document_id: int
    source: str
    created_at: datetime
    overall: str
    results: list[RuleResultOut]


class ApplicationOut(BaseModel):
    id: int
    student_id: int
    donem: str
    ucretli: bool
    firma_adi: str = ""
    baslama_tarihi: date | None = None
    bitis_tarihi: date | None = None
    status: AppStatus
    created_at: datetime
    updated_at: datetime


class ObjectionIn(BaseModel):
    rule_no: int = Field(examples=[20])
    aciklama: str = Field(default="", max_length=500)


class ObjectionOut(BaseModel):
    id: int
    run_id: int
    rule_no: int
    aciklama: str
    created_at: datetime


class StudentInfo(BaseModel):
    ad_soyad: str
    ogrenci_no: str | None
    email: str


class ApplicationListItem(ApplicationOut):
    """Liste satırı: komisyonun tarayabilmesi için öğrenci + son denetim özeti."""

    ogrenci: StudentInfo
    hatali_maddeler: list[int]
    belirsiz_maddeler: list[int]
    itiraz_sayisi: int


class SayfaNotuOut(BaseModel):
    sayfa: int
    ozet: str
    dikkat: str | None


class DefterSummaryOut(BaseModel):
    source: str
    created_at: datetime
    genel_ozet: str | None
    sayfalar: list[SayfaNotuOut]
    error: str | None


class DefterRevisionOut(BaseModel):
    id: int
    document_id: int
    sayfalar: list[int]
    aciklama: str
    created_at: datetime
    resolved_document_id: int | None


class DefterInfo(BaseModel):
    """Son defter sürümü, özeti ve sayfa ret geçmişi (Adım 7)."""

    document_id: int
    version: int
    sayfa_sayisi: int
    ozet: DefterSummaryOut | None   # None: özet henüz hazırlanıyor
    acik_talep: DefterRevisionOut | None
    talepler: list[DefterRevisionOut]


class ApplicationDetail(ApplicationOut):
    ogrenci: StudentInfo
    eksik_belgeler: list[DocType]
    documents: list[DocumentOut]
    history: list[HistoryOut]
    son_denetim: AuditRunOut | None
    itirazlar: list[ObjectionOut]
    defter: DefterInfo | None = None


class FormKayitOut(BaseModel):
    uyarilar: list[str]     # tarih kuralları: kaydı engellemez, komisyon karar verir
    basvuru: ApplicationDetail


class DecisionIn(BaseModel):
    karar: Literal["onay", "duzeltme"]
    aciklama: str = Field(default="", max_length=1000, description="Düzeltme isteğinde zorunlu: öğrenciye gidecek not")


class SettingsOut(BaseModel):
    buro_eposta: str | None


class SettingsIn(BaseModel):
    buro_eposta: str = Field(examples=["staj-burosu@ornek.edu.tr"])


class BatchIn(BaseModel):
    application_ids: list[int] = Field(min_length=1, max_length=50)


class BatchOut(BaseModel):
    id: int
    recipient: str
    delivery: str
    created_at: datetime
    application_ids: list[int]


class NotifySettingsOut(BaseModel):
    channel: Literal["eposta", "telegram"]
    telegram_chat_id: str | None
    email: str
    telegram_bot_ready: bool = Field(description="Sunucuda bot token tanımlı mı (değilse mesajlar dosyaya yazılır)")


class NotifySettingsIn(BaseModel):
    channel: Literal["eposta", "telegram"]
    telegram_chat_id: str | None = Field(default=None, max_length=21)


class NotificationOut(BaseModel):
    id: int
    application_id: int | None
    event: str
    channel: str
    subject: str
    body: str
    delivery: str
    error: str | None
    created_at: datetime
    sent_at: datetime | None
    read_at: datetime | None = None


class RevisionIn(BaseModel):
    sayfalar: list[int] = Field(min_length=1, max_length=100, examples=[[3, 7]])
    aciklama: str = Field(min_length=1, max_length=1000)


class TransferOut(BaseModel):
    application_id: int
    ogrenci_no: str
    ad_soyad: str
    donem: str
    firma: str
    baslama: str
    bitis: str
    created_at: datetime


class ChatIn(BaseModel):
    soru: str = Field(min_length=1, max_length=500, examples=["Staj kaç iş günü olmalı?"])


class ChatOut(BaseModel):
    tur: Literal["cevap", "konu_disi", "bilinmiyor"]
    yanit: str
    soru_id: int | None = None      # bilinmiyor → komisyona iletilen sorunun kimliği


class ChatQuestionOut(BaseModel):
    id: int
    soru: str
    yanit: str | None
    sss: bool
    bot: bool
    onaylandi_at: datetime | None
    created_at: datetime
    answered_at: datetime | None
    ogrenci: StudentInfo | None = None


class ChatAnswerIn(BaseModel):
    yanit: str = Field(min_length=1, max_length=2000)
    sss_ekle: bool = Field(default=False, description="Yanıt chatbot'un bilgi kaynağına eklensin mi?")


class TopluAktarIn(BaseModel):
    application_ids: list[int] = Field(min_length=1, max_length=200)


class TopluHata(BaseModel):
    application_id: int
    neden: str


class TopluAktarOut(BaseModel):
    tamamlanan: list[int]
    hatali: list[TopluHata]


class OkunduIn(BaseModel):
    ids: list[int] | None = Field(default=None, description="Boş: tüm bildirimler okundu")


class SayiOut(BaseModel):
    sayi: int


# --- Panolar -------------------------------------------------------------------

class TarihOut(BaseModel):
    ad: str
    tarih: date


class OgrenciPanel(BaseModel):
    """Öğrenci ana sayfası (gereksinim §3.2): staj sürecinin tek ekranda özeti."""

    basvuru: ApplicationDetail | None
    basvuru_sayisi: int
    sicil_fisi_alindi: bool
    yapilacaklar: list[str]
    onemli_tarihler: list[TarihOut]
    son_bildirimler: list[NotificationOut]
    okunmamis: int


class KomisyonPanel(BaseModel):
    """Yetkili paneli (gereksinim §3.5)."""

    toplam: int
    durumlar: dict[str, int]
    bekleyen_inceleme: int
    eksik_evrak: int
    buroya_gonderilecek: int
    okul_onayi_bekleyen: int
    defter_bekleyen: int
    tamamlanmaya_hazir: int
    chat_bekleyen: int
    chat_inceleme: int
    okunmamis: int


# --- Ayarlar -------------------------------------------------------------------

class KaynakOut(BaseModel):
    ad: Literal["yonerge", "sss"]
    metin: str
    ozel: bool = Field(description="True: komisyon düzenledi; False: varsayılan dosya")


class KaynakIn(BaseModel):
    metin: str | None = Field(default=None, max_length=200_000, description="None: varsayılana dön")


class DonemOut(BaseModel):
    egitim_yili: str
    butunleme_bitis: date
    guz_baslangic: date | None
    en_erken_baslama: date
    en_gec_bitis: date | None
    ozel: bool


class DonemIn(BaseModel):
    egitim_yili: str = Field(pattern=r"^\d{4}-\d{2}$", examples=["2026-27"])
    butunleme_bitis: date
    guz_baslangic: date | None = None


class KullaniciOut(UserOut):
    created_at: datetime


class KullaniciIn(BaseModel):
    email: str
    ad_soyad: str = Field(min_length=3, max_length=120)
    role: Literal["komisyon", "danisman"]
    password: str = Field(min_length=8)


class RolIn(BaseModel):
    role: Literal["komisyon", "danisman"]
