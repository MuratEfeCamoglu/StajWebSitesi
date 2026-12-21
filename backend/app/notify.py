"""Bildirimler: durum değişince öğrenciye e-posta ya da Telegram mesajı.

Akış: workflow.transition() → queue() bildirim satırını aynı işleme ekler → commit olunca
deliver() kullanıcının kanalından gönderir (ayrı iş parçacığında; testte hemen).
Kanal ayarı yoksa ileti dosyaya yazılır (e-posta: outbox/*.eml, Telegram: outbox/telegram/*.txt).
"""

from __future__ import annotations

import json
import re
import threading
import urllib.error
import urllib.request
import uuid
from datetime import datetime
from pathlib import Path

from sqlalchemy import event, inspect
from sqlalchemy.orm import Session as OrmSession
from sqlmodel import Session, select

from . import config
from .models import AppStatus as S
from .models import (Application, AuditResultRecord, AuditRun, Channel, Notification, NotifyPref, User, now)
from .office import MailError, send_mail

CHAT_ID_RE = re.compile(r"^-?\d{3,20}$")
FOOTER = "\n\n— Staj Otomasyonu (ders projesi). Ayrıntılar: Başvurularım sayfası."


class TelegramError(Exception):
    pass


def _failed_rules(session: Session, app_id: int) -> str:
    run = session.exec(select(AuditRun).where(AuditRun.application_id == app_id)
                       .order_by(AuditRun.id.desc())).first()
    if run is None:
        return ""
    rows = session.exec(select(AuditResultRecord).where(AuditResultRecord.run_id == run.id,
                                                        AuditResultRecord.verdict == "yanlış")
                        .order_by(AuditResultRecord.rule_no)).all()
    return "".join(f"\n• {r.rule_no}. {r.title}\n  {r.reason}" for r in rows)


def render(session: Session, app: Application, new: S, note: str) -> tuple[str, str] | None:
    """Duruma göre (konu, metin); bildirilmeyecek durumlarda None. Metinler proje raporu §4'ten."""
    head = f"{app.donem} zorunlu staj başvurunuz"
    match new:
        case S.ON_DENETIM_UYGUN:
            return ("Ön denetim tamamlandı",
                    f"{head}: ön denetimde hata bulunmadı. Komisyon onayı bekleniyor.")
        case S.ON_DENETIM_HATALI:
            return ("Eksiklikler tespit edildi",
                    f"{head}: eksiklikler tespit edilmiştir. İlgili evrakı düzeltip tekrar yükleyiniz."
                    + (f"\n\nHatalı maddeler:{rules}" if (rules := _failed_rules(session, app.id)) else ""))
        case S.DUZELTME_ISTENDI:
            reason = note.removeprefix("Komisyon düzeltme istedi: ")
            return ("Komisyon düzeltme istedi",
                    f"{head}: eksiklikler tespit edilmiştir. Evrakı düzeltip tekrar yükleyiniz.\n\n"
                    f"Komisyon notu: {reason}")
        case S.ONAYLANDI:
            return ("Staj evraklarınız onaylandı",
                    f"{head}: staj evraklarınız doğru olarak onaylanmıştır. "
                    "Sigorta işlemleri için staj bürosuna gönderilecek.")
        case S.BUROYA_GONDERILDI:
            return ("Başvurunuz staj bürosuna gönderildi",
                    f"{head} sigorta işlemleri için staj bürosuna gönderildi. "
                    "Okul onay belgesi hazırlanınca bildirilecek.")
        case S.OKUL_ONAYI_VERILDI:
            return ("Okul onay belgeniz hazır",
                    f"{head}: okulun imzaladığı staj kabul belgesi sisteme yüklendi. Belgeyi indirip firmanıza "
                    "gösterin. İşe başlamadan e-Devlet'ten sigorta girişinizin yapıldığını kontrol edin.")
        case S.DEFTER_DUZELTME_ISTENDI:
            pages, _, reason = note.removeprefix("Defter sayfaları kabul edilmedi: ").partition(". Not: ")
            return ("Staj defterinizde düzeltme istendi",
                    f"{app.donem} staj defterinizin {pages}. sayfaları kabul edilmedi. "
                    "İlgili sayfaları düzeltip yalnız bu sayfaları yeniden yükleyiniz."
                    + (f"\n\nKomisyon notu: {reason}" if reason else ""))
        case S.DEFTER_KABUL_EDILDI:
            return ("Staj defteriniz kabul edildi",
                    f"{app.donem} staj defteriniz staj komisyonu tarafından kabul edilmiştir. "
                    "Sicil fişi kontrolünden sonra staj süreciniz tamamlanacak.")
        case S.TAMAMLANDI:
            return ("Staj süreciniz tamamlandı",
                    f"{app.donem} zorunlu stajınız: staj süreciniz staj komisyonu tarafından tamamlanmıştır, "
                    "danışmanınızın not girişi beklenmektedir.")
    return None


def pref_for(session: Session, user_id: int) -> NotifyPref:
    return session.get(NotifyPref, user_id) or NotifyPref(user_id=user_id)


def queue(session: Session, app: Application, new: S, actor: User, note: str) -> None:
    """transition() çağırır. Yalnız şablonu olan durumlar bildirilir; öğrencinin kendi işlemi
    (belge yükleme → YUKLENDI) şablonsuzdur. YZ denetimi öğrenci adına çalışsa da sonucu bildirilir."""
    msg = render(session, app, new, note)
    if msg is not None:
        queue_user(session, app.student_id, new.value, *msg, application_id=app.id)


def in_app(session: Session, user_id: int, event: str, subject: str, body: str,
           application_id: int | None = None) -> None:
    """Yalnız sistem içi bildirim merkezine düşer (e-posta/Telegram gönderilmez): öğrencinin kendi işlemleri."""
    session.add(Notification(user_id=user_id, application_id=application_id, event=event,
                             channel=pref_for(session, user_id).channel, subject=subject, body=body,
                             delivery="sistem", sent_at=now()))


def queue_user(session: Session, user_id: int, event: str, subject: str, body: str,
               application_id: int | None = None) -> None:
    """Bildirimi işleme ekler; commit olunca kullanıcının kanalından gönderilir."""
    n = Notification(user_id=user_id, application_id=application_id, event=event,
                     channel=pref_for(session, user_id).channel, subject=subject, body=body + FOOTER)
    session.add(n)
    session.info.setdefault("notify", []).append(n)


@event.listens_for(OrmSession, "after_commit")
def _after_commit(session: OrmSession) -> None:
    pending = session.info.pop("notify", [])
    ids = [ident[0] for n in pending if (ident := inspect(n).identity)]
    if not ids:
        return
    if config.NOTIFY_SYNC:
        for i in ids:
            deliver(i)
    else:
        threading.Thread(target=lambda: [deliver(i) for i in ids], daemon=True).start()


@event.listens_for(OrmSession, "after_rollback")
def _after_rollback(session: OrmSession) -> None:
    session.info.pop("notify", None)


def send_telegram(chat_id: str, text: str) -> str:
    """Bot API sendMessage; token yoksa dosyaya yazar. Teslim yolunu döndürür."""
    if not config.TELEGRAM_BOT_TOKEN:
        out = Path(config.STORAGE_DIR) / "outbox" / "telegram"
        out.mkdir(parents=True, exist_ok=True)
        path = out / f"{datetime.now():%Y%m%d-%H%M%S}-{uuid.uuid4().hex[:6]}.txt"
        path.write_text(f"chat_id: {chat_id}\n\n{text}\n", encoding="utf-8")
        print(f"[telegram] bot token yok; mesaj kaydedildi: {path}")
        return "dosya"
    url = f"{config.TELEGRAM_API_URL}/bot{config.TELEGRAM_BOT_TOKEN}/sendMessage"
    req = urllib.request.Request(url, data=json.dumps({"chat_id": chat_id, "text": text}).encode(),
                                 headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=15) as r:
            body = json.loads(r.read() or b"{}")
    except urllib.error.HTTPError as e:  # mesajda URL (token) yer almaz
        try:
            desc = json.loads(e.read()).get("description", "")
        except ValueError:
            desc = ""
        raise TelegramError(f"Telegram reddetti ({e.code}) {desc}".strip()) from None
    except (urllib.error.URLError, OSError, ValueError) as e:
        raise TelegramError(f"Telegram'a ulaşılamadı: {type(e).__name__}") from None
    if not body.get("ok"):
        raise TelegramError(f"Telegram reddetti: {body.get('description', '')}")
    return "telegram"


def deliver(notification_id: int) -> Notification:
    from .db import engine

    with Session(engine) as session:
        n = session.get(Notification, notification_id)
        user = session.get(User, n.user_id)
        pref = pref_for(session, n.user_id)
        try:
            if n.channel == Channel.TELEGRAM:
                if not pref.telegram_chat_id:
                    raise TelegramError("Telegram sohbet kimliği girilmemiş.")
                n.delivery = send_telegram(pref.telegram_chat_id, f"{n.subject}\n\n{n.body}")
            else:
                n.delivery = send_mail(user.email, f"Staj Otomasyonu: {n.subject}", n.body)
            n.error = None
        except (MailError, TelegramError) as e:
            n.delivery, n.error = "hata", str(e)
        n.sent_at = now()
        session.add(n)
        session.commit()
        session.refresh(n)
        return n
