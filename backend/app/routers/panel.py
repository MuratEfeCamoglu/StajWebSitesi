"""Rol bazlı ana sayfalar: öğrenci "Staj Bilgileri" (§3.2) ve yetkili paneli (§3.5)."""

from __future__ import annotations

from collections import Counter
from datetime import date

from fastapi import APIRouter, Depends
from sqlmodel import Session, select

from .. import config
from ..audit.calendar import current_windows, window_for
from ..auth import require_role
from ..db import get_session
from ..models import AppStatus as S
from ..models import Application, ChatQuestion, DocType, Notification, Role, User
from ..schemas import KomisyonPanel, NotificationOut, OgrenciPanel, TarihOut
from .applications import detail, latest_documents
from .notifications import unread_count

router = APIRouter(prefix="/panel", tags=["panel"])

BELGE_AD = {"EK1": "EK-1", "EK2": "EK-2", "EXCEL": "Excel başvuru tablosu"}

INCELEMEDE = "Belgeleriniz komisyon incelemesinde; kararı bekleyin."
TODO = {
    S.TASLAK: "EK-1 staj başvuru formunu yükleyin.",
    S.YUKLENDI: INCELEMEDE,
    S.ON_DENETIM_UYGUN: INCELEMEDE,
    S.ON_DENETIM_HATALI: INCELEMEDE,
    S.DUZELTME_ISTENDI: "Komisyon düzeltme istedi: nota göre belgeleri yeniden yükleyin.",
    S.ONAYLANDI: "Evraklarınız onaylandı; staj bürosuna gönderilmesini bekleyin.",
    S.BUROYA_GONDERILDI: "Sigorta girişi için staj bürosu işlemde; okul onay belgesini bekleyin.",
    S.OKUL_ONAYI_VERILDI: "Okul onay belgesini indirip firmaya verin; e-Devlet'ten sigorta girişinizi kontrol edin. "
                          "Staj bitince defteri ve sicil fişini yükleyin.",
    S.DEFTER_YUKLENDI: "Defteriniz komisyon incelemesinde.",
    S.DEFTER_DUZELTME_ISTENDI: "Reddedilen defter sayfalarını düzeltip yalnız o sayfaları yükleyin.",
    S.DEFTER_KABUL_EDILDI: "Defteriniz kabul edildi; final onay bekleniyor.",
    S.TAMAMLANDI: "Staj süreciniz tamamlandı; danışmanınızın not girişi bekleniyor.",
}


def _dates(app: Application | None) -> list[TarihOut]:
    out: list[TarihOut] = []
    if app and app.baslama_tarihi:
        out.append(TarihOut(ad="Staj başlangıcı", tarih=app.baslama_tarihi))
    if app and app.bitis_tarihi:
        out.append(TarihOut(ad="Staj bitişi", tarih=app.bitis_tarihi))
    today = config.audit_date(date.today())
    w = window_for(app.baslama_tarihi) if app and app.baslama_tarihi else next(iter(current_windows(today)), None)
    if w:
        out.append(TarihOut(ad=f"{w.egitim_yili} yaz stajı en erken başlama", tarih=w.earliest_start))
        if w.latest_end:
            out.append(TarihOut(ad=f"{w.egitim_yili} yaz stajı en geç bitiş", tarih=w.latest_end))
    return sorted(out, key=lambda x: x.tarih)


@router.get("/ogrenci", response_model=OgrenciPanel)
def ogrenci_panel(user: User = Depends(require_role(Role.OGRENCI)), session: Session = Depends(get_session)):
    apps = session.exec(select(Application).where(Application.student_id == user.id)
                        .order_by(Application.id.desc())).all()
    app = apps[0] if apps else None
    d = detail(session, app, user) if app else None
    todo = [TODO[app.status]] if app else ["Henüz başvurunuz yok: \"Staj Başvurusu Yap\" ile başlayın."]
    if d and d.eksik_belgeler and app.status in (S.TASLAK, S.YUKLENDI, S.ON_DENETIM_HATALI, S.DUZELTME_ISTENDI):
        todo.append("Eksik belgeler: " + ", ".join(BELGE_AD.get(x.value, x.value) for x in d.eksik_belgeler))
    sicil = bool(app) and DocType.SICIL_FISI in latest_documents(session, app.id)
    if app and not sicil and app.status in (S.DEFTER_YUKLENDI, S.DEFTER_DUZELTME_ISTENDI, S.DEFTER_KABUL_EDILDI):
        todo.append("Sicil fişini yükleyin; final onay için gerekli.")
    notes = session.exec(select(Notification).where(Notification.user_id == user.id)
                         .order_by(Notification.id.desc()).limit(5)).all()
    return OgrenciPanel(
        basvuru=d, basvuru_sayisi=len(apps),
        sicil_fisi_alindi=sicil,
        yapilacaklar=todo, onemli_tarihler=_dates(app), son_bildirimler=[NotificationOut.model_validate(n, from_attributes=True) for n in notes],
        okunmamis=unread_count(session, user.id))


@router.get("/komisyon", response_model=KomisyonPanel)
def komisyon_panel(user: User = Depends(require_role(Role.KOMISYON)), session: Session = Depends(get_session)):
    c = Counter(session.exec(select(Application.status)).all())
    qs = session.exec(select(ChatQuestion)).all()
    ready = 0
    for a in session.exec(select(Application).where(Application.status == S.DEFTER_KABUL_EDILDI)).all():
        ready += DocType.SICIL_FISI in latest_documents(session, a.id)
    return KomisyonPanel(
        toplam=sum(c.values()), durumlar={s.value: c.get(s, 0) for s in S},
        bekleyen_inceleme=c[S.YUKLENDI] + c[S.ON_DENETIM_UYGUN] + c[S.ON_DENETIM_HATALI],
        eksik_evrak=c[S.TASLAK] + c[S.DUZELTME_ISTENDI],
        buroya_gonderilecek=c[S.ONAYLANDI], okul_onayi_bekleyen=c[S.BUROYA_GONDERILDI],
        defter_bekleyen=c[S.DEFTER_YUKLENDI], tamamlanmaya_hazir=ready,
        chat_bekleyen=sum(q.yanit is None for q in qs),
        chat_inceleme=sum(q.bot and q.answered_by is None for q in qs),
        okunmamis=unread_count(session, user.id))
