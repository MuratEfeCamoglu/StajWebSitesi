"""Komisyon ayarları + staj bürosuna toplu gönderim (Adım 5)."""

from __future__ import annotations

import secrets
from datetime import date, datetime

from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlmodel import Session, select

from .. import config, storage
from ..audit.validators import is_valid_email
from ..auth import require_role
from ..db import get_session
from ..models import AppStatus, Application, Batch, BatchItem, DocType, FormTaslak, Role, Setting, User, now
from ..office import XLSX_MIME, MailError, Row, build_demo_approval, build_excel, send_mail
from ..schemas import BatchIn, BatchOut, FormVerisi, SettingsIn, SettingsOut
from ..workflow import transition
from .applications import last_run, run_fields, save_document

router = APIRouter(tags=["komisyon"])
komisyon = require_role(Role.KOMISYON)

BURO_KEY = "buro_eposta"
DEMO_BURO_EPOSTA = "buro@ornek.edu.tr"


def get_setting(session: Session, key: str) -> str | None:
    row = session.get(Setting, key)
    return row.value if row else None


@router.get("/settings", response_model=SettingsOut)
def read_settings(_: User = Depends(komisyon), session: Session = Depends(get_session)):
    return SettingsOut(buro_eposta=get_setting(session, BURO_KEY))


@router.put("/settings", response_model=SettingsOut)
def update_settings(body: SettingsIn, _: User = Depends(komisyon), session: Session = Depends(get_session)):
    email = body.buro_eposta.strip()
    if not is_valid_email(email):
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, "Geçerli bir e-posta adresi girin.")
    row = session.get(Setting, BURO_KEY) or Setting(key=BURO_KEY, value=email)
    row.value, row.updated_at = email, now()
    session.add(row)
    session.commit()
    return SettingsOut(buro_eposta=email)


def batch_out(session: Session, b: Batch) -> BatchOut:
    ids = session.exec(select(BatchItem.application_id).where(BatchItem.batch_id == b.id)).all()
    return BatchOut(id=b.id, recipient=b.recipient, delivery=b.delivery, created_at=b.created_at,
                    application_ids=sorted(ids))


def excel_row(session: Session, app: Application) -> Row:
    """Denetimde EK-1'den okunanlar; denetim yapılmadıysa başvurudaki bilgiler (TC yalnız EK-1'den gelir)."""
    student = session.get(User, app.student_id)
    f = run_fields(last_run(session, app.id))
    taslak = session.get(FormTaslak, app.id)
    gun = str(FormVerisi.model_validate_json(taslak.data_json).staj_gun_sayisi) if taslak else ""

    def tarih(d: date | None) -> str:
        return f"{d:%d.%m.%Y}" if d else ""

    def v(key: str) -> str:
        return (f.get(key) or "").strip()

    return Row(
        ogrenci_no=student.ogrenci_no or v("ogrenci_no"), ad_soyad=student.ad_soyad, tc_kimlik=v("tc_kimlik"),
        donem=app.donem, ucretli=app.ucretli, firma=v("firma_adi") or app.firma_adi,
        baslama=v("baslama_tarihi") or tarih(app.baslama_tarihi), bitis=v("bitis_tarihi") or tarih(app.bitis_tarihi),
        gun=v("staj_gun_sayisi") or gun, eposta=student.email,
    )


@router.post("/batches", response_model=BatchOut, status_code=201)
def create_batch(body: BatchIn, user: User = Depends(komisyon), session: Session = Depends(get_session)):
    """Onaylı başvuruları tek Excel'de staj bürosuna e-postalar; başvurular BUROYA_GONDERILDI olur.
    STAJ_DEMO_BURO=1 ise büro onayı da hemen verilir (OKUL_ONAYI_VERILDI)."""
    demo = config.demo_buro()
    recipient = get_setting(session, BURO_KEY) or (DEMO_BURO_EPOSTA if demo else None)
    if not recipient:
        raise HTTPException(status.HTTP_409_CONFLICT, "Önce ayarlardan staj bürosu e-posta adresini girin.")
    ids = list(dict.fromkeys(body.application_ids))
    apps = [session.get(Application, i) for i in ids]
    missing = [i for i, a in zip(ids, apps) if a is None]
    if missing:
        raise HTTPException(status.HTTP_404_NOT_FOUND, f"Başvuru bulunamadı: {missing}")
    not_ready = [a.id for a in apps if a.status != AppStatus.ONAYLANDI]
    if not_ready:
        raise HTTPException(status.HTTP_409_CONFLICT, f"Yalnız onaylanmış başvurular gönderilebilir: {not_ready}")

    rows = [excel_row(session, a) for a in apps]
    data = build_excel(rows)
    stamp = datetime.now().strftime("%Y%m%d-%H%M")
    name = f"onayli-stajlar-{stamp}.xlsx"  # e-postadaki ek adı
    # depoda benzersiz ad: aynı dakikadaki gönderimler ezilmez
    ref = storage.save(f"batches/{stamp}-{secrets.token_hex(4)}.xlsx", data, "/".join(XLSX_MIME))

    body_text = (
        "Merhaba,\n\n"
        f"Komisyonca onaylanan {len(rows)} öğrencinin zorunlu staj bilgileri ekteki Excel dosyasındadır.\n"
        "Okul onay belgelerinin hazırlanmasını rica ederiz.\n\n"
        "Bu ileti Dijital Staj Otomasyonu (ders projesi) tarafından gönderildi.\n"
    )
    try:
        delivery = send_mail(recipient, f"Onaylı zorunlu staj listesi ({len(rows)} öğrenci)", body_text, (name, data))
    except MailError as e:
        storage.delete(ref)
        raise HTTPException(status.HTTP_502_BAD_GATEWAY, str(e)) from e

    batch = Batch(recipient=recipient, file_path=ref, delivery=delivery, created_by=user.id)
    session.add(batch)
    session.flush()
    for a, row in zip(apps, rows):
        session.add(BatchItem(batch_id=batch.id, application_id=a.id))
        transition(session, a, AppStatus.BUROYA_GONDERILDI, user,
                   f"Staj bürosuna gönderildi (gönderim #{batch.id}, {recipient}).")
        if demo:
            save_document(session, a, DocType.ONAY_BELGESI, build_demo_approval(row),
                          "demo-onay-belgesi.pdf", "application/pdf")
            transition(session, a, AppStatus.OKUL_ONAYI_VERILDI, user,
                       "Demo: büro onayı otomatik verildi, temsilî onay belgesi eklendi. "
                       "İşe başlamadan e-Devlet'ten sigorta girişinizi kontrol edin.")
    session.commit()
    return batch_out(session, batch)


@router.get("/batches", response_model=list[BatchOut])
def list_batches(_: User = Depends(komisyon), session: Session = Depends(get_session)):
    return [batch_out(session, b) for b in session.exec(select(Batch).order_by(Batch.id.desc())).all()]


@router.get("/batches/{batch_id}/file", response_class=Response)
def download_batch(batch_id: int, _: User = Depends(komisyon), session: Session = Depends(get_session)):
    b = session.get(Batch, batch_id)
    if b is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Gönderim bulunamadı.")
    return storage.file_response(b.file_path, f"gonderim-{b.id}.xlsx", "/".join(XLSX_MIME))
