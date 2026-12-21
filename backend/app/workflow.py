"""Başvuru durum makinesi: izinli geçişler + durum geçmişi kaydı."""

from __future__ import annotations

from fastapi import HTTPException, status
from sqlmodel import Session

from . import notify

from .models import AppStatus as S
from .models import Application, StatusHistory, User, now

# Komisyon kararı öncesi: öğrenci belge yükleyebilir, denetim tekrar çalışabilir.
REVIEWABLE = {S.YUKLENDI, S.ON_DENETIM_UYGUN, S.ON_DENETIM_HATALI, S.DUZELTME_ISTENDI}
_OPEN = {S.YUKLENDI, S.ON_DENETIM_UYGUN, S.ON_DENETIM_HATALI, S.DUZELTME_ISTENDI, S.ONAYLANDI}

TRANSITIONS: dict[S, set[S]] = {
    S.TASLAK: {S.YUKLENDI},
    **{s: _OPEN for s in REVIEWABLE},
    S.ONAYLANDI: {S.DUZELTME_ISTENDI, S.BUROYA_GONDERILDI},
    S.BUROYA_GONDERILDI: {S.OKUL_ONAYI_VERILDI},
    S.OKUL_ONAYI_VERILDI: {S.OKUL_ONAYI_VERILDI, S.DEFTER_YUKLENDI},  # onay belgesinin yeni sürümü / defter
    S.DEFTER_YUKLENDI: {S.DEFTER_YUKLENDI, S.DEFTER_DUZELTME_ISTENDI, S.DEFTER_KABUL_EDILDI},
    S.DEFTER_DUZELTME_ISTENDI: {S.DEFTER_YUKLENDI},
    S.DEFTER_KABUL_EDILDI: {S.TAMAMLANDI},
}

# Defter aşaması: öğrenci defter yükleyebilir, komisyon sicil fişi ekleyebilir.
DEFTER_STAGE = {S.OKUL_ONAYI_VERILDI, S.DEFTER_YUKLENDI, S.DEFTER_DUZELTME_ISTENDI}
# Sicil fişi: defter kabul edildikten sonra, final onaydan önce de eklenebilir.
SICIL_STAGE = DEFTER_STAGE | {S.DEFTER_KABUL_EDILDI}

# Öğrencinin belge yükleyebildiği durumlar (onaydan sonra kilitli).
STUDENT_EDITABLE = {S.TASLAK} | REVIEWABLE


def can_transition(old: S, new: S) -> bool:
    return new in TRANSITIONS.get(old, set())


def transition(session: Session, app: Application, new: S, actor: User, note: str = "") -> None:
    old = app.status
    if not can_transition(old, new):
        raise HTTPException(status.HTTP_409_CONFLICT, f"{old.value} → {new.value} geçişi yapılamaz.")
    app.status = new
    app.updated_at = now()
    session.add(app)
    session.add(StatusHistory(application_id=app.id, old_status=old, new_status=new, actor_id=actor.id, note=note))
    notify.queue(session, app, new, actor, note)
