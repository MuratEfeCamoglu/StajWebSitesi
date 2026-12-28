"""Staj formlarını sitede doldurma: bilgiler bir kez girilir, EK-1/EK-2 imza için indirilir, Excel kendiliğinden eklenir."""

from __future__ import annotations

import json
from datetime import date
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlmodel import Session

from .. import config, demo, formlar
from ..audit import validators as v
from ..auth import require_role, verify_password
from ..db import get_session
from ..models import Application, DocType, FormTaslak, Role, User, now
from ..schemas import FormIn, FormKayitOut, FormOut, FormPdfIn, FormVerisi
from ..workflow import STUDENT_EDITABLE
from .applications import detail, get_app_for, latest_documents, save_document

router = APIRouter(prefix="/applications/{app_id}/form", tags=["staj formları"])
XLSX = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"


def _tc(user: User, value: str) -> str:
    """TC saklanmaz; başvurudan önce doğrulanan numarayla (özeti) aynı olmalı."""
    tc = v.extract_tc(value)
    if not tc or not user.tc_hash or not verify_password(tc, user.tc_hash):
        raise HTTPException(status.HTTP_403_FORBIDDEN, "TC kimlik numarası hesabınızda doğrulanan numarayla eşleşmiyor.")
    return tc


def _editable(session: Session, app_id: int, user: User) -> Application:
    app = get_app_for(session, app_id, user)
    if app.status not in STUDENT_EDITABLE:
        raise HTTPException(status.HTTP_409_CONFLICT, "Başvuru komisyon tarafından onaylandı; form değiştirilemez.")
    return app


def form_onerisi(app: Application, user: User) -> dict:
    """Kayıt yokken forma gelen bilgiler: başvurudan bilinenler; demo öğrencide kalanı da dolu."""
    return (demo.FORM if demo.demo_mi(user) else {}) | {
        "firma_adi": app.firma_adi, "baslama_tarihi": app.baslama_tarihi, "bitis_tarihi": app.bitis_tarihi,
        "onay_tarihi": config.audit_date(date.today()),
    }


@router.get("", response_model=FormOut)
def form_getir(app_id: int, user: User = Depends(require_role(Role.OGRENCI)), session: Session = Depends(get_session)):
    app = get_app_for(session, app_id, user)
    row = session.get(FormTaslak, app.id)
    if row:
        return FormOut(kayitli=True, veri=json.loads(row.data_json))
    return FormOut(kayitli=False, veri=form_onerisi(app, user))


@router.put("", response_model=FormKayitOut)
def form_kaydet(app_id: int, body: FormIn, user: User = Depends(require_role(Role.OGRENCI)),
                session: Session = Depends(get_session)):
    """Bilgileri denetler ve kaydeder. Ücretli stajda EK-3 Excel'i imza istemediği için doğrudan başvuruya eklenir."""
    app = _editable(session, app_id, user)
    tc = _tc(user, body.tc_kimlik_no)
    veri = FormVerisi.model_validate(body.model_dump(exclude={"tc_kimlik_no"}))
    hatalar, uyarilar = formlar.denetle(veri, user, tc, app.ucretli, config.audit_date(date.today()))
    if hatalar:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, " ".join(hatalar))

    data = veri.model_dump_json()
    row = session.get(FormTaslak, app.id)
    changed = row is None or row.data_json != data
    row = row or FormTaslak(application_id=app.id, data_json=data)
    row.data_json, row.updated_at = data, now()
    session.add(row)
    app.firma_adi, app.baslama_tarihi, app.bitis_tarihi = veri.firma_adi, veri.baslama_tarihi, veri.bitis_tarihi
    session.add(app)
    if app.ucretli and (changed or DocType.EXCEL not in latest_documents(session, app.id)):
        save_document(session, app, DocType.EXCEL, formlar.ek3_xlsx(veri, user, tc),
                      f"EK-3_{user.ogrenci_no}.xlsx", XLSX)
    session.commit()
    session.refresh(app)
    return FormKayitOut(uyarilar=uyarilar, basvuru=detail(session, app, user))


@router.post("/{tur}", response_class=Response)
def form_pdf(app_id: int, tur: Literal["EK1", "EK2"], body: FormPdfIn,
             user: User = Depends(require_role(Role.OGRENCI)), session: Session = Depends(get_session)):
    """Kayıtlı bilgilerle doldurulmuş, imza/kaşe bekleyen resmî form."""
    app = _editable(session, app_id, user)
    if tur == "EK2" and not app.ucretli:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, "EK-2 yalnız ücretli stajda istenir.")
    row = session.get(FormTaslak, app.id)
    if row is None:
        raise HTTPException(status.HTTP_409_CONFLICT, "Önce formu doldurup kaydedin.")
    tc = _tc(user, body.tc_kimlik_no)
    veri = FormVerisi.model_validate_json(row.data_json)
    pdf = formlar.ek1_pdf(veri, user, tc, app.ucretli) if tur == "EK1" else formlar.ek2_pdf(veri, user, tc)
    return Response(pdf, media_type="application/pdf", headers={"Cache-Control": "no-store"})
