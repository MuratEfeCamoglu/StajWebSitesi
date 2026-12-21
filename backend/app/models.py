"""Veritabanı tabloları (SQLite)."""

from __future__ import annotations

from datetime import datetime, timezone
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
    ON_DENETIM_UYGUN = "ON_DENETIM_UYGUN"
    ON_DENETIM_HATALI = "ON_DENETIM_HATALI"
    DUZELTME_ISTENDI = "DUZELTME_ISTENDI"      # komisyon öğrenciden düzeltme istedi
    ONAYLANDI = "ONAYLANDI"                    # komisyon onayladı, büroya gönderilmeyi bekliyor
    BUROYA_GONDERILDI = "BUROYA_GONDERILDI"    # toplu Excel staj bürosuna e-postalandı
    OKUL_ONAYI_VERILDI = "OKUL_ONAYI_VERILDI"  # imzalı okul onay belgesi öğrenciye iletildi


class DocType(str, Enum):
    EK1 = "EK1"
    EK2 = "EK2"
    EXCEL = "EXCEL"
    ONAY_BELGESI = "ONAY_BELGESI"  # okulun imzalı onay belgesi (komisyon yükler)


class User(SQLModel, table=True):
    id: int | None = Field(default=None, primary_key=True)
    email: str = Field(index=True, unique=True)
    password_hash: str
    ad_soyad: str
    role: Role
    ogrenci_no: str | None = None
    kvkk_onay_at: datetime | None = None
    created_at: datetime = Field(default_factory=now)


class AuthToken(SQLModel, table=True):
    token: str = Field(primary_key=True)
    user_id: int = Field(foreign_key="user.id", index=True)
    created_at: datetime = Field(default_factory=now)


class Application(SQLModel, table=True):
    id: int | None = Field(default=None, primary_key=True)
    student_id: int = Field(foreign_key="user.id", index=True)
    donem: str                      # ör. "2025-26"
    ucretli: bool
    status: AppStatus = AppStatus.TASLAK
    created_at: datetime = Field(default_factory=now)
    updated_at: datetime = Field(default_factory=now)


class Document(SQLModel, table=True):
    id: int | None = Field(default=None, primary_key=True)
    application_id: int = Field(foreign_key="application.id", index=True)
    doc_type: DocType
    version: int = 1
    original_name: str
    stored_path: str
    content_type: str
    size: int
    sha256: str
    uploaded_at: datetime = Field(default_factory=now)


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
    """Öğrencinin "imzam/kaşem var" itirazı (madde 19, 20, 22). Komisyon Adım 5'te yanıtlar."""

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
