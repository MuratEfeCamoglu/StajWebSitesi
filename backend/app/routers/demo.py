"""Demo öğrencinin sıradaki belgelerini tek istekle ekler: normal yükleme uçlarının aynısı, dosyalar hazır gelir."""

from __future__ import annotations

import io

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, UploadFile, status
from sqlmodel import Session
from starlette.datastructures import Headers

from .. import demo, formlar
from ..ai import Extractor, get_extractor
from ..ai.defter import DefterSummarizer, get_summarizer
from ..ai.extractor import demo_okuma_kaydet
from ..auth import require_role
from ..db import get_session
from ..models import Application, DocType, FormTaslak, Role, User
from ..schemas import ApplicationDetail, FormVerisi
from ..workflow import DEFTER_STAGE, STUDENT_EDITABLE
from .applications import get_app_for, latest_documents, save_document, upload_document
from .defter import upload_defter, upload_sicil_fisi
from .formlar import XLSX, form_onerisi

router = APIRouter(prefix="/applications/{app_id}/demo-belgeler", tags=["demo"])


def _pdf(data: bytes, ad: str) -> UploadFile:
    return UploadFile(io.BytesIO(data), filename=ad, headers=Headers({"content-type": "application/pdf"}))


def _form(session: Session, app: Application, ogrenci: User) -> FormVerisi:
    row = session.get(FormTaslak, app.id)
    if row is None:  # form sayfası atlandıysa hazır bilgilerle doldurulur
        row = FormTaslak(application_id=app.id,
                         data_json=FormVerisi.model_validate(form_onerisi(app, ogrenci)).model_dump_json())
        session.add(row)
    return FormVerisi.model_validate_json(row.data_json)


@router.post("", response_model=ApplicationDetail, status_code=201)
def demo_belgeler(
    app_id: int,
    background: BackgroundTasks,
    user: User = Depends(require_role(Role.OGRENCI)),
    session: Session = Depends(get_session),
    extractor: Extractor = Depends(get_extractor),
    summarizer: DefterSummarizer = Depends(get_summarizer),
):
    """Onaydan önce: imzalı EK-1 (ücretliyse EK-2 ve Excel de). Okul onayından sonra: staj defteri."""
    if not demo.demo_mi(user):
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Hazır belgeler yalnız demo öğrenci içindir.")
    app = get_app_for(session, app_id, user)
    if app.status in DEFTER_STAGE:
        return upload_defter(app_id, background, _pdf(demo.DEFTER.read_bytes(), "staj_defteri_demo.pdf"),
                             user, session, summarizer)
    if app.status not in STUDENT_EDITABLE:
        raise HTTPException(status.HTTP_409_CONFLICT, "Bu aşamada öğrencinin yükleyeceği belge yok.")

    veri = _form(session, app, user)
    ek1, okuma = demo.imzali_ek1(veri, user, app.ucretli)
    if extractor.name == "fake":
        demo_okuma_kaydet(ek1, okuma)
    if app.ucretli:
        if DocType.EXCEL not in latest_documents(session, app.id):  # form kaydedildiyse zaten eklendi
            save_document(session, app, DocType.EXCEL, formlar.ek3_xlsx(veri, user, demo.TC),
                          f"EK-3_{user.ogrenci_no}.xlsx", XLSX)
        save_document(session, app, DocType.EK2, demo.imzali_ek2(veri, user), "EK-2_demo_imzali.pdf", "application/pdf")
    return upload_document(app_id, DocType.EK1, _pdf(ek1, "EK-1_demo_imzali.pdf"), user, session)


@router.post("/sicil-fisi", response_model=ApplicationDetail, status_code=201)
def demo_sicil_fisi(app_id: int, user: User = Depends(require_role(Role.KOMISYON)),
                    session: Session = Depends(get_session)):
    """Komisyon, demo öğrencinin başvurusuna hazır sicil fişi ekler (fişi öğrenci değil komisyon yükler)."""
    app = get_app_for(session, app_id, user)
    ogrenci = session.get(User, app.student_id)
    if not demo.demo_mi(ogrenci):
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Hazır sicil fişi yalnız demo öğrencinin başvurusuna eklenir.")
    fis = demo.sicil_fisi(_form(session, app, ogrenci), ogrenci)
    return upload_sicil_fisi(app_id, _pdf(fis, "sicil_fisi_demo.pdf"), user, session)
