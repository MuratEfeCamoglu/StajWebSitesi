from __future__ import annotations

import hashlib
import json
import uuid
from dataclasses import asdict
from datetime import date

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile, status
from fastapi.responses import FileResponse
from sqlmodel import Session, select

from .. import config
from ..audit import AuditContext, EK1Fields, Verdict, evaluate_all
from ..auth import current_user, require_role
from ..db import get_session
from ..models import (
    AppStatus,
    Application,
    AuditResultRecord,
    AuditRun,
    Document,
    DocType,
    Role,
    StatusHistory,
    User,
)
from ..schemas import (
    ApplicationDetail,
    ApplicationIn,
    ApplicationOut,
    AuditRunOut,
    DocumentOut,
    HistoryOut,
    RuleResultOut,
)
from ..workflow import transition

router = APIRouter(prefix="/applications", tags=["başvurular"])

ALLOWED_FILES = {
    DocType.EK1: (".pdf", b"%PDF"),
    DocType.EK2: (".pdf", b"%PDF"),
    DocType.EXCEL: (".xlsx", b"PK"),
}


def required_docs(app: Application) -> list[DocType]:
    return [DocType.EK1, DocType.EK2, DocType.EXCEL] if app.ucretli else [DocType.EK1]


def get_app_for(session: Session, app_id: int, user: User) -> Application:
    app = session.get(Application, app_id)
    if app is None or (user.role == Role.OGRENCI and app.student_id != user.id):
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Başvuru bulunamadı.")
    return app


def latest_documents(session: Session, app_id: int) -> dict[DocType, Document]:
    docs = session.exec(
        select(Document).where(Document.application_id == app_id).order_by(Document.version)
    ).all()
    return {d.doc_type: d for d in docs}  # aynı türde son sürüm kalır


def run_out(session: Session, run: AuditRun) -> AuditRunOut:
    rows = session.exec(
        select(AuditResultRecord).where(AuditResultRecord.run_id == run.id).order_by(AuditResultRecord.rule_no)
    ).all()
    results = [RuleResultOut(rule_no=r.rule_no, title=r.title, verdict=r.verdict, reason=r.reason) for r in rows]
    overall = "hatalı" if any(r.verdict == Verdict.YANLIS.value for r in rows) else "uygun"
    return AuditRunOut(
        id=run.id, document_id=run.document_id, source=run.source,
        created_at=run.created_at, overall=overall, results=results,
    )


def detail(session: Session, app: Application) -> ApplicationDetail:
    docs = session.exec(
        select(Document).where(Document.application_id == app.id).order_by(Document.uploaded_at)
    ).all()
    history = session.exec(
        select(StatusHistory).where(StatusHistory.application_id == app.id).order_by(StatusHistory.id)
    ).all()
    last_run = session.exec(
        select(AuditRun).where(AuditRun.application_id == app.id).order_by(AuditRun.id.desc())
    ).first()
    present = latest_documents(session, app.id)
    return ApplicationDetail(
        **ApplicationOut.model_validate(app, from_attributes=True).model_dump(),
        eksik_belgeler=[t for t in required_docs(app) if t not in present],
        documents=[DocumentOut.model_validate(d, from_attributes=True) for d in docs],
        history=[HistoryOut.model_validate(h, from_attributes=True) for h in history],
        son_denetim=run_out(session, last_run) if last_run else None,
    )


# --- Uçlar -------------------------------------------------------------------

@router.post("", response_model=ApplicationDetail, status_code=201)
def create_application(
    body: ApplicationIn,
    user: User = Depends(require_role(Role.OGRENCI)),
    session: Session = Depends(get_session),
):
    app = Application(student_id=user.id, donem=body.donem, ucretli=body.ucretli)
    session.add(app)
    session.flush()
    session.add(StatusHistory(application_id=app.id, old_status=None, new_status=AppStatus.TASLAK,
                              actor_id=user.id, note="Başvuru oluşturuldu."))
    session.commit()
    session.refresh(app)
    return detail(session, app)


@router.get("", response_model=list[ApplicationOut])
def list_applications(
    status_filter: AppStatus | None = None,
    user: User = Depends(current_user),
    session: Session = Depends(get_session),
):
    """Öğrenci yalnız kendi başvurularını, komisyon hepsini görür."""
    if user.role == Role.DANISMAN:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Danışman listesi sonraki adımda.")
    q = select(Application).order_by(Application.id.desc())
    if user.role == Role.OGRENCI:
        q = q.where(Application.student_id == user.id)
    if status_filter:
        q = q.where(Application.status == status_filter)
    return session.exec(q).all()


@router.get("/{app_id}", response_model=ApplicationDetail)
def get_application(app_id: int, user: User = Depends(current_user), session: Session = Depends(get_session)):
    return detail(session, get_app_for(session, app_id, user))


@router.post("/{app_id}/documents", response_model=ApplicationDetail, status_code=201)
async def upload_document(
    app_id: int,
    doc_type: DocType = Form(...),
    file: UploadFile = File(...),
    user: User = Depends(require_role(Role.OGRENCI)),
    session: Session = Depends(get_session),
):
    app = get_app_for(session, app_id, user)
    if doc_type in (DocType.EK2, DocType.EXCEL) and not app.ucretli:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, "EK-2 ve Excel yalnız ücretli stajda istenir.")

    ext, magic = ALLOWED_FILES[doc_type]
    data = await file.read(config.MAX_UPLOAD_BYTES + 1)
    if len(data) > config.MAX_UPLOAD_BYTES:
        raise HTTPException(status.HTTP_413_REQUEST_ENTITY_TOO_LARGE, "Dosya çok büyük.")
    if not data.startswith(magic):
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, f"{doc_type.value} için {ext} dosyası yükleyin.")

    prev = latest_documents(session, app.id).get(doc_type)
    folder = config.STORAGE_DIR / str(app.id)
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / f"{uuid.uuid4().hex}{ext}"
    path.write_bytes(data)

    doc = Document(
        application_id=app.id, doc_type=doc_type, version=(prev.version + 1) if prev else 1,
        original_name=file.filename or f"{doc_type.value}{ext}", stored_path=str(path),
        content_type=file.content_type or "application/octet-stream",
        size=len(data), sha256=hashlib.sha256(data).hexdigest(),
    )
    session.add(doc)
    if doc_type == DocType.EK1:
        transition(session, app, AppStatus.YUKLENDI, user, f"EK-1 yüklendi (sürüm {doc.version}).")
    session.commit()
    session.refresh(app)
    return detail(session, app)


@router.get("/{app_id}/documents/{doc_id}/file")
def download_document(app_id: int, doc_id: int, user: User = Depends(current_user),
                      session: Session = Depends(get_session)):
    get_app_for(session, app_id, user)
    doc = session.get(Document, doc_id)
    if doc is None or doc.application_id != app_id:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Belge bulunamadı.")
    return FileResponse(doc.stored_path, media_type=doc.content_type, filename=doc.original_name)


@router.post("/{app_id}/audit/manual", response_model=AuditRunOut)
def manual_audit(
    app_id: int,
    fields: dict[str, str | None],
    yukleme_tarihi: date | None = None,
    user: User = Depends(require_role(Role.KOMISYON)),
    session: Session = Depends(get_session),
):
    """EK-1 alanlarını elle girerek kural motorunu çalıştırır (YZ gelene kadar test için).

    Alan adları: EK1Fields (ogrenci_no, ad_soyad, tc_kimlik, ..., ogrenci_onay_tarihi).
    Yükleme tarihi olarak son EK-1 belgesinin yüklenme tarihi kullanılır (kural 21);
    geçmiş yıllardan örnek belge denemek için `yukleme_tarihi` ile ezilebilir.
    """
    app = get_app_for(session, app_id, user)
    ek1 = latest_documents(session, app.id).get(DocType.EK1)
    if ek1 is None:
        raise HTTPException(status.HTTP_409_CONFLICT, "Önce EK-1 yüklenmeli.")

    known = set(EK1Fields.__dataclass_fields__)
    unknown = set(fields) - known
    if unknown:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, f"Bilinmeyen alanlar: {sorted(unknown)}")
    ek1_fields = EK1Fields(**fields)

    ctx = AuditContext(upload_date=yukleme_tarihi or ek1.uploaded_at.date())
    results = evaluate_all(ek1_fields, ctx)

    run = AuditRun(application_id=app.id, document_id=ek1.id, source="manuel",
                   fields_json=json.dumps(asdict(ek1_fields), ensure_ascii=False), created_by=user.id)
    session.add(run)
    session.flush()
    for r in results:
        session.add(AuditResultRecord(run_id=run.id, rule_no=r.rule_no, title=r.title,
                                      verdict=r.verdict.value, reason=r.reason))
    failed = [r.rule_no for r in results if r.verdict == Verdict.YANLIS]
    new_status = AppStatus.ON_DENETIM_HATALI if failed else AppStatus.ON_DENETIM_UYGUN
    note = f"Hatalı maddeler: {failed}" if failed else "Kod kurallarının tamamı uygun."
    transition(session, app, new_status, user, note)
    session.commit()
    return run_out(session, run)
