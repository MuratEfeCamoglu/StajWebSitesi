"""Başvuru durum makinesi: izinli geçişler + durum geçmişi kaydı."""

from __future__ import annotations

from fastapi import HTTPException, status
from sqlmodel import Session

from .models import AppStatus as S
from .models import Application, StatusHistory, User, now

TRANSITIONS: dict[S, set[S]] = {
    S.TASLAK: {S.YUKLENDI},
    S.YUKLENDI: {S.YUKLENDI, S.ON_DENETIM_UYGUN, S.ON_DENETIM_HATALI},
    S.ON_DENETIM_UYGUN: {S.YUKLENDI, S.ON_DENETIM_UYGUN, S.ON_DENETIM_HATALI},
    S.ON_DENETIM_HATALI: {S.YUKLENDI, S.ON_DENETIM_UYGUN, S.ON_DENETIM_HATALI},
}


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
