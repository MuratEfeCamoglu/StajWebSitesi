"""API giriş/çıkış şemaları."""

from __future__ import annotations

from datetime import datetime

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


class ApplicationDetail(ApplicationOut):
    eksik_belgeler: list[DocType]
    documents: list[DocumentOut]
    history: list[HistoryOut]
    son_denetim: AuditRunOut | None
    itirazlar: list[ObjectionOut]
