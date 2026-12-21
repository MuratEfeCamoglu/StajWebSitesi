"""API giriş/çıkış şemaları."""

from __future__ import annotations

from datetime import datetime

from typing import Literal

from pydantic import BaseModel, Field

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


class ApplicationIn(BaseModel):
    donem: str = Field(examples=["2025-26"])
    ucretli: bool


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


class SssItem(BaseModel):
    soru: str
    cevap: str


class BilgiOut(BaseModel):
    """Herkese açık staj belgeleri: yönerge maddeleri + sık sorulan sorular."""
    yonerge_baslik: str
    yonerge: list[str]
    sss: list[SssItem]


class ChatQuestionOut(BaseModel):
    id: int
    soru: str
    yanit: str | None
    sss: bool
    created_at: datetime
    answered_at: datetime | None
    ogrenci: StudentInfo | None = None


class ChatAnswerIn(BaseModel):
    yanit: str = Field(min_length=1, max_length=2000)
    sss_ekle: bool = Field(default=False, description="Yanıt chatbot'un bilgi kaynağına eklensin mi?")
