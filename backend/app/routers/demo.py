"""Demo öğrencinin sıradaki belgelerini tek istekle ekler: normal yükleme uçlarının aynısı, dosyalar hazır gelir."""

from __future__ import annotations

import io
import logging

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, UploadFile, status
from sqlmodel import Session, delete, or_, select
from starlette.datastructures import Headers

from .. import demo, formlar, storage
from ..ai import Extractor, get_extractor
from ..ai.defter import DefterSummarizer, get_summarizer
from ..ai.extractor import demo_okuma_kaydet
from ..auth import require_role
from ..db import get_session
from ..models import (
    Application, AuditResultRecord, AuditRun, Batch, BatchItem, DefterRevision, DefterSummary, DocType, Document,
    FormTaslak, KimlikDogrulama, Notification, Objection, Role, StatusHistory, Transfer, User,
)
from ..schemas import ApplicationDetail, FormVerisi
from ..workflow import DEFTER_STAGE, STUDENT_EDITABLE
from .applications import get_app_for, latest_documents, save_document, upload_document
from .defter import upload_defter, upload_sicil_fisi
from .formlar import XLSX, form_onerisi

router = APIRouter(prefix="/applications/{app_id}/demo-belgeler", tags=["demo"])
sifirla_router = APIRouter(tags=["demo"])
log = logging.getLogger(__name__)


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
def demo_sicil_fisi(app_id: int, user: User = Depends(require_role(Role.OGRENCI)),
                    session: Session = Depends(get_session)):
    """Okul onayından final onaya kadar: hazır doldurulmuş sicil fişi."""
    if not demo.demo_mi(user):
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Hazır belgeler yalnız demo öğrenci içindir.")
    app = get_app_for(session, app_id, user)
    fis = demo.sicil_fisi(_form(session, app, user), user)
    return upload_sicil_fisi(app_id, _pdf(fis, "sicil_fisi_demo.pdf"), user, session)


@sifirla_router.post("/demo/sifirla", status_code=204)
def demo_sifirla(user: User = Depends(require_role(Role.OGRENCI)), session: Session = Depends(get_session)) -> None:
    """Demo öğrencinin başvurularını, belgelerini ve bildirimlerini siler: süreç baştan denenir."""
    if not demo.demo_mi(user):
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Sıfırlama yalnız demo öğrenci içindir.")
    apps = session.exec(select(Application.id).where(Application.student_id == user.id)).all()
    docs = session.exec(select(Document).where(Document.application_id.in_(apps))).all()
    doc_ids, dosyalar = [d.id for d in docs], [d.stored_path for d in docs]
    runs = session.exec(select(AuditRun.id).where(AuditRun.application_id.in_(apps))).all()
    batches = session.exec(select(BatchItem.batch_id).where(BatchItem.application_id.in_(apps)).distinct()).all()

    # Yabancı anahtarlar: önce bağlı satırlar.
    for kosul in (
        delete(AuditResultRecord).where(AuditResultRecord.run_id.in_(runs)),
        delete(Objection).where(Objection.application_id.in_(apps)),
        delete(AuditRun).where(AuditRun.id.in_(runs)),
        delete(DefterRevision).where(DefterRevision.application_id.in_(apps)),
        delete(DefterSummary).where(DefterSummary.document_id.in_(doc_ids)),
        delete(Transfer).where(Transfer.application_id.in_(apps)),
        delete(BatchItem).where(BatchItem.application_id.in_(apps)),
        delete(Notification).where(or_(Notification.user_id == user.id, Notification.application_id.in_(apps))),
        delete(StatusHistory).where(StatusHistory.application_id.in_(apps)),
        delete(FormTaslak).where(FormTaslak.application_id.in_(apps)),
        delete(Document).where(Document.id.in_(doc_ids)),
        delete(Application).where(Application.id.in_(apps)),
        delete(KimlikDogrulama).where(KimlikDogrulama.user_id == user.id),
    ):
        session.exec(kosul)
    # Başka öğrencinin de bulunduğu büro gönderimi kalır; yalnız boşalan silinir.
    for batch in session.exec(select(Batch).where(Batch.id.in_(batches))).all():
        if session.exec(select(BatchItem).where(BatchItem.batch_id == batch.id)).first() is None:
            dosyalar.append(batch.file_path)
            session.delete(batch)
    user.tc_hash = None
    session.add(user)
    session.commit()

    for ref in dosyalar:  # kayıtlar silindi: depo hatası sıfırlamayı bozmaz, dosya sahipsiz kalır
        try:
            storage.delete(ref)
        except Exception:
            log.exception("Demo dosyası silinemedi")
