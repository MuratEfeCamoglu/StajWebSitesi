"""Veritabanı tabloları (lokalde SQLite, yayında Postgres)."""

from __future__ import annotations

from datetime import date, datetime, timezone
from enum import Enum

from sqlmodel import Field, SQLModel


def now() -> datetime:
    return datetime.now(timezone.utc)


class Role(str, Enum):
    OGRENCI = "ogrenci"
    KOMISYON = "komisyon"
    DANISMAN = "danisman"


class AppStatus(str, Enum):
    """Başvuru durumları. Sonraki adımlarda yenileri eklenecek."""

    TASLAK = "TASLAK"
    YUKLENDI = "YUKLENDI"
    ON_DENETIM_UYGUN = "ON_DENETIM_UYGUN"    # artık verilmez; eski kayıtlarda YUKLENDI gibi işlenir
    ON_DENETIM_HATALI = "ON_DENETIM_HATALI"
    DUZELTME_ISTENDI = "DUZELTME_ISTENDI"      # komisyon öğrenciden düzeltme istedi
    ONAYLANDI = "ONAYLANDI"                    # komisyon onayladı, büroya gönderilmeyi bekliyor
    BUROYA_GONDERILDI = "BUROYA_GONDERILDI"    # toplu Excel staj bürosuna e-postalandı
    OKUL_ONAYI_VERILDI = "OKUL_ONAYI_VERILDI"  # imzalı okul onay belgesi öğrenciye iletildi
    DEFTER_YUKLENDI = "DEFTER_YUKLENDI"        # staj sonrası defter yüklendi, komisyon inceliyor
    DEFTER_DUZELTME_ISTENDI = "DEFTER_DUZELTME_ISTENDI"  # komisyon bazı sayfaları kabul etmedi
    DEFTER_KABUL_EDILDI = "DEFTER_KABUL_EDILDI"  # komisyon defteri kabul etti; sicil fişi + final bekleniyor
    TAMAMLANDI = "TAMAMLANDI"                  # final onay; danışman listesine aktarıldı


class DocType(str, Enum):
    EK1 = "EK1"
    EK2 = "EK2"
    EXCEL = "EXCEL"
    ONAY_BELGESI = "ONAY_BELGESI"  # okulun imzalı onay belgesi (komisyon yükler)
    DEFTER = "DEFTER"              # taranmış staj defteri (öğrenci yükler)
    SICIL_FISI = "SICIL_FISI"      # elden gelen mühürlü sicil fişinin taraması (komisyon, arşiv)


class User(SQLModel, table=True):
    id: int | None = Field(default=None, primary_key=True)
    email: str = Field(index=True, unique=True)
    password_hash: str
    ad_soyad: str
    role: Role
    ogrenci_no: str | None = None
    tc_hash: str | None = None      # ilk kimlik doğrulamada kaydedilir (TC'nin kendisi saklanmaz)
    kvkk_onay_at: datetime | None = None
    created_at: datetime = Field(default_factory=now)


class AuthToken(SQLModel, table=True):
    token: str = Field(primary_key=True)
    user_id: int = Field(foreign_key="user.id", index=True)
    created_at: datetime = Field(default_factory=now)


class Application(SQLModel, table=True):
    id: int | None = Field(default=None, primary_key=True)
    student_id: int = Field(foreign_key="user.id", index=True)
    donem: str                      # ör. "2026-27"
    ucretli: bool
    firma_adi: str = ""             # başvuru formu (EK-1'den bağımsız, öğrencinin beyanı)
    baslama_tarihi: date | None = None
    bitis_tarihi: date | None = None
    status: AppStatus = AppStatus.TASLAK
    created_at: datetime = Field(default_factory=now)
    updated_at: datetime = Field(default_factory=now)


class Document(SQLModel, table=True):
    id: int | None = Field(default=None, primary_key=True)
    application_id: int = Field(foreign_key="application.id", index=True)
    doc_type: DocType
    version: int = 1
    original_name: str
    stored_path: str                # storage.save() referansı (dosya yolu ya da Blob adresi)
    content_type: str
    size: int
    sha256: str
    uploaded_at: datetime = Field(default_factory=now)


class FormTaslak(SQLModel, table=True):
    """Sitede doldurulan EK-1/EK-2/EK-3 bilgileri (TC kimlik no hariç; o her indirmede sorulur)."""

    application_id: int = Field(foreign_key="application.id", primary_key=True)
    data_json: str
    updated_at: datetime = Field(default_factory=now)


class StatusHistory(SQLModel, table=True):
    id: int | None = Field(default=None, primary_key=True)
    application_id: int = Field(foreign_key="application.id", index=True)
    old_status: AppStatus | None
    new_status: AppStatus
    actor_id: int = Field(foreign_key="user.id")
    note: str = ""
    created_at: datetime = Field(default_factory=now)


class AuditRun(SQLModel, table=True):
    id: int | None = Field(default=None, primary_key=True)
    application_id: int = Field(foreign_key="application.id", index=True)
    document_id: int = Field(foreign_key="document.id")
    source: str                     # "manuel" (Adım 2), "yz" (Adım 3)
    fields_json: str
    created_by: int = Field(foreign_key="user.id")
    created_at: datetime = Field(default_factory=now)


class AuditResultRecord(SQLModel, table=True):
    id: int | None = Field(default=None, primary_key=True)
    run_id: int = Field(foreign_key="auditrun.id", index=True)
    rule_no: int
    title: str
    verdict: str
    reason: str


class Objection(SQLModel, table=True):
    """Öğrencinin "imzam/kaşem var" itirazı (madde 19, 20, 22). Artık alınmıyor; eski kayıtlar komisyona görünür."""

    id: int | None = Field(default=None, primary_key=True)
    application_id: int = Field(foreign_key="application.id", index=True)
    run_id: int = Field(foreign_key="auditrun.id")
    rule_no: int
    aciklama: str
    created_by: int = Field(foreign_key="user.id")
    created_at: datetime = Field(default_factory=now)


class Setting(SQLModel, table=True):
    """Basit anahtar/değer ayarları (ör. staj bürosu e-posta adresi)."""

    key: str = Field(primary_key=True)
    value: str
    updated_at: datetime = Field(default_factory=now)


class Batch(SQLModel, table=True):
    """Staj bürosuna toplu gönderim: onaylı başvurular tek Excel'de, e-posta ekinde."""

    id: int | None = Field(default=None, primary_key=True)
    recipient: str
    file_path: str
    delivery: str                   # "smtp" ya da "dosya" (geliştirmede .eml olarak kaydedilir)
    created_by: int = Field(foreign_key="user.id")
    created_at: datetime = Field(default_factory=now)


class BatchItem(SQLModel, table=True):
    batch_id: int = Field(foreign_key="batch.id", primary_key=True)
    application_id: int = Field(foreign_key="application.id", primary_key=True)


class Channel(str, Enum):
    EPOSTA = "eposta"
    TELEGRAM = "telegram"


class NotifyPref(SQLModel, table=True):
    """Kullanıcının bildirim kanalı (rapor: yalnız e-posta ya da Telegram). Satır yoksa e-posta."""

    user_id: int = Field(foreign_key="user.id", primary_key=True)
    channel: Channel = Channel.EPOSTA
    telegram_chat_id: str | None = None
    updated_at: datetime = Field(default_factory=now)


class Notification(SQLModel, table=True):
    """Gönderilen (ya da gönderilemeyen) her bildirim; web'de de listelenir."""

    id: int | None = Field(default=None, primary_key=True)
    user_id: int = Field(foreign_key="user.id", index=True)
    application_id: int | None = Field(default=None, foreign_key="application.id")
    event: str                      # durum adı ya da "TEST"
    channel: Channel
    subject: str
    body: str
    delivery: str = "bekliyor"      # bekliyor | smtp | telegram | dosya | hata
    read_at: datetime | None = None  # sistem içi bildirim merkezi: okundu zamanı
    error: str | None = None
    created_at: datetime = Field(default_factory=now)
    sent_at: datetime | None = None


class DefterSummary(SQLModel, table=True):
    """Bir defter sürümünün YZ özeti (genel + sayfa sayfa)."""

    id: int | None = Field(default=None, primary_key=True)
    document_id: int = Field(foreign_key="document.id", index=True)
    source: str                     # "claude" | "fake"
    summary_json: str | None = None
    error: str | None = None
    created_at: datetime = Field(default_factory=now)


class DefterRevision(SQLModel, table=True):
    """Komisyonun kabul etmediği defter sayfaları; öğrenci yalnız bu sayfaları yeniden yükler."""

    id: int | None = Field(default=None, primary_key=True)
    application_id: int = Field(foreign_key="application.id", index=True)
    document_id: int = Field(foreign_key="document.id")   # reddedilen defter sürümü
    pages: str                      # "3,7" (1'den başlar)
    note: str
    created_by: int = Field(foreign_key="user.id")
    created_at: datetime = Field(default_factory=now)
    resolved_document_id: int | None = Field(default=None, foreign_key="document.id")


class Transfer(SQLModel, table=True):
    """Final onayda danışman listesine aktarılan satır (OBS not girişi için)."""

    application_id: int = Field(foreign_key="application.id", primary_key=True)
    ogrenci_no: str
    ad_soyad: str
    donem: str
    firma: str
    baslama: str
    bitis: str
    created_by: int = Field(foreign_key="user.id")
    created_at: datetime = Field(default_factory=now)


class ChatQuestion(SQLModel, table=True):
    """Chatbot'a sorulan staj sorusu (Adım 8). bot=False: yanıtlanamadı, komisyona düştü.
    bot=True: chatbot yanıtladı; komisyon inceler → onaylar ("yanıt doğrudur") ya da düzeltir."""

    id: int | None = Field(default=None, primary_key=True)
    user_id: int = Field(foreign_key="user.id", index=True)
    soru: str
    yanit: str | None = None
    sss: bool = False               # komisyon onayladı → chatbot bilgi kaynağına eklendi
    bot: bool = False               # yanıtı chatbot verdi
    onaylandi_at: datetime | None = None  # komisyon bot yanıtını doğru buldu
    answered_by: int | None = Field(default=None, foreign_key="user.id")
    created_at: datetime = Field(default_factory=now)
    answered_at: datetime | None = None


class KimlikDogrulama(SQLModel, table=True):
    """Başvuru formundan önce yapılan kimlik doğrulaması: kısa ömürlü, tek kullanımlık."""

    token: str = Field(primary_key=True)
    user_id: int = Field(foreign_key="user.id", index=True)
    expires_at: datetime
    used: bool = False
