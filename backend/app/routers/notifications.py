"""Kullanıcının bildirim kanalı ayarı, test mesajı ve bildirim geçmişi."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status
from sqlmodel import Session, select

from .. import config
from ..auth import current_user
from ..db import get_session
from ..models import Channel, Notification, User, now
from ..notify import CHAT_ID_RE, deliver, pref_for
from ..schemas import NotificationOut, NotifySettingsIn, NotifySettingsOut, OkunduIn, SayiOut

router = APIRouter(prefix="/notifications", tags=["bildirimler"])


def settings_out(session: Session, user: User) -> NotifySettingsOut:
    p = pref_for(session, user.id)
    return NotifySettingsOut(channel=p.channel.value, telegram_chat_id=p.telegram_chat_id, email=user.email,
                             telegram_bot_ready=bool(config.TELEGRAM_BOT_TOKEN))


@router.get("/settings", response_model=NotifySettingsOut)
def get_settings(user: User = Depends(current_user), session: Session = Depends(get_session)):
    return settings_out(session, user)


@router.put("/settings", response_model=NotifySettingsOut)
def put_settings(body: NotifySettingsIn, user: User = Depends(current_user), session: Session = Depends(get_session)):
    chat = (body.telegram_chat_id or "").strip() or None
    if chat and not CHAT_ID_RE.match(chat):
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, "Telegram sohbet kimliği yalnız rakamlardan oluşur.")
    if body.channel == "telegram" and not chat:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, "Telegram için sohbet kimliği gerekli.")
    p = pref_for(session, user.id)
    p.channel, p.telegram_chat_id, p.updated_at = Channel(body.channel), chat, now()
    session.add(p)
    session.commit()
    return settings_out(session, user)


@router.post("/test", response_model=NotificationOut, status_code=201)
def send_test(user: User = Depends(current_user), session: Session = Depends(get_session)):
    """Seçili kanaldan deneme mesajı; sonucu beklenir (hata varsa yanıtta görünür)."""
    n = Notification(user_id=user.id, event="TEST", channel=pref_for(session, user.id).channel,
                     subject="Deneme bildirimi",
                     body="Bildirim ayarınız çalışıyor. Başvurunuzun durumu değişince buradan haber alacaksınız.")
    session.add(n)
    session.commit()
    return deliver(n.id)


@router.get("", response_model=list[NotificationOut])
def list_notifications(user: User = Depends(current_user), session: Session = Depends(get_session)):
    return session.exec(select(Notification).where(Notification.user_id == user.id)
                        .order_by(Notification.id.desc()).limit(50)).all()


def unread_count(session: Session, user_id: int) -> int:
    return len(session.exec(select(Notification.id).where(Notification.user_id == user_id,
                                                          Notification.read_at == None)).all())  # noqa: E711


@router.get("/okunmamis", response_model=SayiOut)
def unread(user: User = Depends(current_user), session: Session = Depends(get_session)):
    """Bildirim merkezi rozeti."""
    return SayiOut(sayi=unread_count(session, user.id))


@router.post("/okundu", response_model=SayiOut)
def mark_read(body: OkunduIn, user: User = Depends(current_user), session: Session = Depends(get_session)):
    """Seçilen (ya da tüm) bildirimleri okundu işaretler; kalan okunmamış sayısını döner."""
    q = select(Notification).where(Notification.user_id == user.id, Notification.read_at == None)  # noqa: E711
    if body.ids is not None:
        q = q.where(Notification.id.in_(body.ids))
    t = now()
    for n in session.exec(q).all():
        n.read_at = t
        session.add(n)
    session.commit()
    return SayiOut(sayi=unread_count(session, user.id))
