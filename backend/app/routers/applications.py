from __future__ import annotations

import hashlib
import json
import uuid
from dataclasses import asdict
from datetime import date

from fastapi import APIRouter, BackgroundTasks, Depends, File, Form, HTTPException, Response, UploadFile, status
from sqlmodel import Session, select

from .. import config, storage
from ..ai import ExtractionError, Extractor, get_extractor, run_ai_audit
from ..audit import AuditContext, EK1Fields, RuleResult, Verdict, evaluate_all
from ..auth import current_user, require_role
from ..db import engine, get_session
from .auth import use_kimlik
from ..notify import in_app
from ..defter import defter_info
from ..models import (
    AppStatus,
    Application,
    AuditResultRecord,
    AuditRun,
    Document,
    DocType,
    Objection,
    Role,
    StatusHistory,
    User,
)
from ..schemas import (
    ApplicationDetail,
    ApplicationIn,
    ApplicationListItem,
    ApplicationOut,
    DecisionIn,
    AuditRunOut,
    DocumentOut,
    HistoryOut,
    ObjectionIn,
    ObjectionOut,
    RuleResultOut,
    StudentInfo,
)
from ..workflow import REVIEWABLE, STUDENT_EDITABLE, transition

router = APIRouter(prefix="/applications", tags=["başvurular"])

ALLOWED_FILES = {
    DocType.EK1: (".pdf", b"%PDF"),
    DocType.EK2: (".pdf", b"%PDF"),
    DocType.EXCEL: (".xlsx", b"PK"),
    DocType.ONAY_BELGESI: (".pdf", b"%PDF"),
    DocType.DEFTER: (".pdf", b"%PDF"),
    DocType.SICIL_FISI: (".pdf", b"%PDF"),
}
# Bu türler kendi uçlarından yüklenir (onay belgesi, defter, sicil fişi).
OWN_ENDPOINT = {DocType.ONAY_BELGESI: "Onay belgesini komisyon yükler.",
                DocType.DEFTER: "Defteri staj defteri bölümünden yükleyin.",
                DocType.SICIL_FISI: "Sicil fişini komisyon yükler."}


def required_docs(app: Application) -> list[DocType]:
    return [DocType.EK1, DocType.EK2, DocType.EXCEL] if app.ucretli else [DocType.EK1]


def get_app_for(session: Session, app_id: int, user: User) -> Application:
    if user.role == Role.DANISMAN:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Danışmanlar yalnız tamamlanan stajlar listesini görür.")
    app = session.get(Application, app_id)
    if app is None or (user.role == Role.OGRENCI and app.student_id != user.id):
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Başvuru bulunamadı.")
    return app


def latest_documents(session: Session, app_id: int) -> dict[DocType, Document]:
    docs = session.exec(
        select(Document).where(Document.application_id == app_id).order_by(Document.version)
    ).all()
    return {d.doc_type: d for d in docs}  # aynı türde son sürüm kalır


def student_info(session: Session, app: Application) -> StudentInfo:
    u = session.get(User, app.student_id)
    return StudentInfo(ad_soyad=u.ad_soyad, ogrenci_no=u.ogrenci_no, email=u.email)


def last_run(session: Session, app_id: int) -> AuditRun | None:
    return session.exec(
        select(AuditRun).where(AuditRun.application_id == app_id).order_by(AuditRun.id.desc())
    ).first()


def run_fields(run: AuditRun | None) -> dict:
    """Denetimde okunan EK-1 alanları (YZ çıktısı {"alanlar": ...}, manuel düz sözlük)."""
    if run is None:
        return {}
    data = json.loads(run.fields_json)
    return data.get("alanlar", data)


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


HIDDEN_FROM_STUDENT = {DocType.SICIL_FISI}  # mühürlü zarfla gelen fiş öğrenciye gösterilmez


def detail(session: Session, app: Application, viewer: User | None = None) -> ApplicationDetail:
    docs = session.exec(
        select(Document).where(Document.application_id == app.id).order_by(Document.uploaded_at)
    ).all()
    if viewer is not None and viewer.role == Role.OGRENCI:
        docs = [d for d in docs if d.doc_type not in HIDDEN_FROM_STUDENT]
    history = session.exec(
        select(StatusHistory).where(StatusHistory.application_id == app.id).order_by(StatusHistory.id)
    ).all()
    run = last_run(session, app.id)
    present = latest_documents(session, app.id)
    objections = session.exec(
        select(Objection).where(Objection.application_id == app.id).order_by(Objection.id)
    ).all()
    return ApplicationDetail(
        **ApplicationOut.model_validate(app, from_attributes=True).model_dump(),
        ogrenci=student_info(session, app),
        eksik_belgeler=[t for t in required_docs(app) if t not in present],
        documents=[DocumentOut.model_validate(d, from_attributes=True) for d in docs],
        history=[HistoryOut.model_validate(h, from_attributes=True) for h in history],
        son_denetim=run_out(session, run) if run else None,
        itirazlar=[ObjectionOut.model_validate(o, from_attributes=True) for o in objections],
        defter=defter_info(session, app.id),
    )


def save_run(session: Session, app: Application, doc: Document, source: str, fields: dict,
             results: list[RuleResult], actor: User) -> AuditRun:
    """Denetim sonucunu kaydeder ve başvuru durumunu günceller (commit çağırana kalır)."""
    run = AuditRun(application_id=app.id, document_id=doc.id, source=source,
                   fields_json=json.dumps(fields, ensure_ascii=False), created_by=actor.id)
    session.add(run)
    session.flush()
    for r in results:
        session.add(AuditResultRecord(run_id=run.id, rule_no=r.rule_no, title=r.title,
                                      verdict=r.verdict.value, reason=r.reason))
    failed = [r.rule_no for r in results if r.verdict == Verdict.YANLIS]
    unsure = [r.rule_no for r in results if r.verdict == Verdict.BELIRSIZ]
    who = "YZ" if source == "yz" else "Manuel"
    parts = [f"{who} ön denetimi: " + (f"hatalı maddeler {failed}" if failed else "hatalı madde yok")]
    if unsure:
        parts.append(f"komisyon bakmalı {unsure}")
    new_status = AppStatus.ON_DENETIM_HATALI if failed else AppStatus.ON_DENETIM_UYGUN
    transition(session, app, new_status, actor, "; ".join(parts) + ".")
    return run


def ai_audit_in_background(app_id: int, doc_id: int, actor_id: int, extractor: Extractor) -> None:
    """Yükleme sonrası YZ denetimi; istekten bağımsız kendi oturumunu açar."""
    with Session(engine) as session:
        app = session.get(Application, app_id)
        doc = session.get(Document, doc_id)
        actor = session.get(User, actor_id)
        if latest_documents(session, app_id).get(DocType.EK1) != doc:
            return  # bu arada yeni sürüm yüklendi; onun görevi çalışacak
        if app.status not in REVIEWABLE:
            return  # komisyon bu arada karar verdi
        try:
            res = run_ai_audit(storage.read(doc.stored_path), config.audit_date(doc.uploaded_at.date()), extractor)
        except Exception as e:  # noqa: BLE001 - YZ hatası yüklemeyi bozmamalı
            msg = str(e) if isinstance(e, ExtractionError) else f"{type(e).__name__}: {e}"
            transition(session, app, AppStatus.YUKLENDI, actor, f"YZ ön denetimi yapılamadı: {msg}")
            session.commit()
            return
        save_run(session, app, doc, "yz", res.to_json_dict(), res.results, actor)
        session.commit()


def read_upload(file: UploadFile, doc_type: DocType) -> bytes:
    """Boyut + dosya imzası kontrolüyle okur (defter taraması için ayrı, daha büyük sınır)."""
    ext, magic = ALLOWED_FILES[doc_type]
    limit = config.MAX_DEFTER_BYTES if doc_type == DocType.DEFTER else config.MAX_UPLOAD_BYTES
    data = file.file.read(limit + 1)
    if len(data) > limit:
        raise HTTPException(status.HTTP_413_REQUEST_ENTITY_TOO_LARGE, f"Dosya çok büyük (en fazla {limit // (1024 * 1024)} MB).")
    if not data.startswith(magic):
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, f"{doc_type.value} için {ext} dosyası yükleyin.")
    return data


def store_document(session: Session, app: Application, doc_type: DocType, file: UploadFile) -> Document:
    """Dosyayı doğrular, depoya yazar, yeni sürüm olarak ekler (commit çağırana kalır)."""
    data = read_upload(file, doc_type)
    return save_document(session, app, doc_type, data, file.filename, file.content_type)


def save_document(session: Session, app: Application, doc_type: DocType, data: bytes,
                  filename: str | None, content_type: str | None) -> Document:
    ext, _ = ALLOWED_FILES[doc_type]

    prev = latest_documents(session, app.id).get(doc_type)
    content_type = content_type or "application/octet-stream"
    ref = storage.save(f"{app.id}/{uuid.uuid4().hex}{ext}", data, content_type)

    doc = Document(
        application_id=app.id, doc_type=doc_type, version=(prev.version + 1) if prev else 1,
        original_name=filename or f"{doc_type.value}{ext}", stored_path=ref,
        content_type=content_type,
        size=len(data), sha256=hashlib.sha256(data).hexdigest(),
    )
    session.add(doc)
    return doc


def run_task(background: BackgroundTasks, fn, *args) -> None:
    """Uzun işi yanıttan sonraya bırakır; Vercel'de (config.INLINE_TASKS) hemen çalıştırır."""
    if config.INLINE_TASKS:
        fn(*args)
    else:
        background.add_task(fn, *args)


# --- Uçlar -------------------------------------------------------------------

@router.post("", response_model=ApplicationDetail, status_code=201)
def create_application(
    body: ApplicationIn,
    user: User = Depends(require_role(Role.OGRENCI)),
    session: Session = Depends(get_session),
):
    use_kimlik(session, user, body.dogrulama)
    if body.bitis_tarihi <= body.baslama_tarihi:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, "Bitiş tarihi başlama tarihinden sonra olmalı.")
    app = Application(student_id=user.id, donem=body.donem, ucretli=body.ucretli, firma_adi=body.firma_adi.strip(),
                      baslama_tarihi=body.baslama_tarihi, bitis_tarihi=body.bitis_tarihi)
    session.add(app)
    session.flush()
    session.add(StatusHistory(application_id=app.id, old_status=None, new_status=AppStatus.TASLAK,
                              actor_id=user.id, note="Başvuru oluşturuldu."))
    session.commit()
    session.refresh(app)
    return detail(session, app)


@router.get("", response_model=list[ApplicationListItem])
def list_applications(
    status_filter: AppStatus | None = None,
    q: str | None = None,
    user: User = Depends(current_user),
    session: Session = Depends(get_session),
):
    """Öğrenci yalnız kendi başvurularını, komisyon hepsini görür. q: ad, öğrenci no, e-posta ya da firma."""
    if user.role == Role.DANISMAN:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Danışmanlar /transfers listesini kullanır.")
    query = select(Application).order_by(Application.id.desc())
    if user.role == Role.OGRENCI:
        query = query.where(Application.student_id == user.id)
    if status_filter:
        query = query.where(Application.status == status_filter)
    needle = (q or "").strip().casefold()
    out = []
    for app in session.exec(query).all():
        if needle:
            s = session.get(User, app.student_id)
            hay = f"{s.ad_soyad} {s.ogrenci_no or ''} {s.email} {app.firma_adi}".casefold()
            if needle not in hay:
                continue
        run = last_run(session, app.id)
        rows = session.exec(select(AuditResultRecord).where(AuditResultRecord.run_id == run.id)).all() if run else []
        n_obj = len(session.exec(select(Objection.id).where(Objection.application_id == app.id)).all())
        out.append(ApplicationListItem(
            **ApplicationOut.model_validate(app, from_attributes=True).model_dump(),
            ogrenci=student_info(session, app),
            hatali_maddeler=[r.rule_no for r in rows if r.verdict == Verdict.YANLIS.value],
            belirsiz_maddeler=[r.rule_no for r in rows if r.verdict == Verdict.BELIRSIZ.value],
            itiraz_sayisi=n_obj,
        ))
    return out


@router.get("/{app_id}", response_model=ApplicationDetail)
def get_application(app_id: int, user: User = Depends(current_user), session: Session = Depends(get_session)):
    return detail(session, get_app_for(session, app_id, user), user)


@router.post("/{app_id}/documents", response_model=ApplicationDetail, status_code=201)
def upload_document(
    app_id: int,
    background: BackgroundTasks,
    doc_type: DocType = Form(...),
    file: UploadFile = File(...),
    user: User = Depends(require_role(Role.OGRENCI)),
    session: Session = Depends(get_session),
    extractor: Extractor = Depends(get_extractor),
):
    app = get_app_for(session, app_id, user)
    if doc_type in OWN_ENDPOINT:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, OWN_ENDPOINT[doc_type])
    if app.status not in STUDENT_EDITABLE:
        raise HTTPException(status.HTTP_409_CONFLICT, "Başvuru komisyon tarafından onaylandı; belgeler değiştirilemez.")
    if doc_type in (DocType.EK2, DocType.EXCEL) and not app.ucretli:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, "EK-2 ve Excel yalnız ücretli stajda istenir.")

    doc = store_document(session, app, doc_type, file)
    if doc_type == DocType.EK1:
        first = app.status == AppStatus.TASLAK
        transition(session, app, AppStatus.YUKLENDI, user, f"EK-1 yüklendi (sürüm {doc.version}).")
        if first:
            in_app(session, user.id, "BASVURU_GONDERILDI", "Başvurunuz gönderildi",
                   f"{app.donem} zorunlu staj başvurunuz alındı; ön denetim ve komisyon incelemesi bekleniyor.",
                   application_id=app.id)
    session.commit()
    if doc_type == DocType.EK1 and config.ai_auto():
        run_task(background, ai_audit_in_background, app.id, doc.id, user.id, extractor)
    session.refresh(app)
    return detail(session, app, user)


@router.get("/{app_id}/documents/{doc_id}/file", response_class=Response)
def download_document(app_id: int, doc_id: int, user: User = Depends(current_user),
                      session: Session = Depends(get_session)):
    get_app_for(session, app_id, user)
    doc = session.get(Document, doc_id)
    if doc is None or doc.application_id != app_id or (
            user.role == Role.OGRENCI and doc.doc_type in HIDDEN_FROM_STUDENT):
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Belge bulunamadı.")
    return storage.file_response(doc.stored_path, doc.original_name, doc.content_type)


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

    ctx = AuditContext(upload_date=yukleme_tarihi or config.audit_date(ek1.uploaded_at.date()))
    results = evaluate_all(ek1_fields, ctx)

    run = save_run(session, app, ek1, "manuel", asdict(ek1_fields), results, user)
    session.commit()
    return run_out(session, run)


@router.post("/{app_id}/audit/ai", response_model=AuditRunOut)
def ai_audit(
    app_id: int,
    yukleme_tarihi: date | None = None,
    user: User = Depends(require_role(Role.KOMISYON)),
    session: Session = Depends(get_session),
    extractor: Extractor = Depends(get_extractor),
):
    """Son EK-1 üzerinde YZ ön denetimini (yeniden) çalıştırır: 25 maddenin tamamı."""
    app = get_app_for(session, app_id, user)
    ek1 = latest_documents(session, app.id).get(DocType.EK1)
    if ek1 is None:
        raise HTTPException(status.HTTP_409_CONFLICT, "Önce EK-1 yüklenmeli.")
    try:
        res = run_ai_audit(storage.read(ek1.stored_path), yukleme_tarihi or config.audit_date(ek1.uploaded_at.date()), extractor)
    except ExtractionError as e:
        raise HTTPException(status.HTTP_502_BAD_GATEWAY, f"YZ ön denetimi yapılamadı: {e}") from e
    run = save_run(session, app, ek1, "yz", res.to_json_dict(), res.results, user)
    session.commit()
    return run_out(session, run)


OBJECTABLE_RULES = {19, 20, 22}  # ıslak imza/kaşe maddeleri


@router.post("/{app_id}/objections", response_model=ApplicationDetail, status_code=201)
def object_to_rule(
    app_id: int,
    body: ObjectionIn,
    user: User = Depends(require_role(Role.OGRENCI)),
    session: Session = Depends(get_session),
):
    """"İmzam/kaşem var" itirazı: son denetimde 19, 20 ya da 22. madde yanlış/belirsiz ise."""
    app = get_app_for(session, app_id, user)
    if body.rule_no not in OBJECTABLE_RULES:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, "Yalnız 19, 20 ve 22. maddelere itiraz edilebilir.")
    run = session.exec(
        select(AuditRun).where(AuditRun.application_id == app.id).order_by(AuditRun.id.desc())
    ).first()
    rec = run and session.exec(
        select(AuditResultRecord).where(AuditResultRecord.run_id == run.id, AuditResultRecord.rule_no == body.rule_no)
    ).first()
    if rec is None or rec.verdict == Verdict.DOGRU.value:
        raise HTTPException(status.HTTP_409_CONFLICT, "Bu madde son denetimde hatalı değil.")
    exists = session.exec(select(Objection).where(Objection.run_id == run.id, Objection.rule_no == body.rule_no)).first()
    if exists:
        raise HTTPException(status.HTTP_409_CONFLICT, "Bu maddeye zaten itiraz edildi.")
    session.add(Objection(application_id=app.id, run_id=run.id, rule_no=body.rule_no,
                          aciklama=body.aciklama.strip(), created_by=user.id))
    session.add(StatusHistory(application_id=app.id, old_status=app.status, new_status=app.status, actor_id=user.id,
                              note=f"Öğrenci {body.rule_no}. maddeye itiraz etti (imza/kaşe ıslak)."))
    session.commit()
    return detail(session, app, user)


# --- Komisyon kararı + okul onay belgesi (Adım 5) ------------------------------

@router.post("/{app_id}/decision", response_model=ApplicationDetail)
def decide(
    app_id: int,
    body: DecisionIn,
    user: User = Depends(require_role(Role.KOMISYON)),
    session: Session = Depends(get_session),
):
    """Komisyon kararı: `onay` (büroya gönderilmeyi bekler) ya da `duzeltme` (öğrenciye not)."""
    app = get_app_for(session, app_id, user)
    note = body.aciklama.strip()
    if body.karar == "duzeltme":
        if not note:
            raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, "Düzeltme isteğinde öğrenciye açıklama yazın.")
        transition(session, app, AppStatus.DUZELTME_ISTENDI, user, f"Komisyon düzeltme istedi: {note}")
    else:
        missing = [t.value for t in required_docs(app) if t not in latest_documents(session, app.id)]
        if missing:
            raise HTTPException(status.HTTP_409_CONFLICT, f"Eksik belge var: {', '.join(missing)}.")
        if app.status not in REVIEWABLE:
            raise HTTPException(status.HTTP_409_CONFLICT, f"{app.status.value} durumundaki başvuru onaylanamaz.")
        transition(session, app, AppStatus.ONAYLANDI, user,
                   "Komisyon onayladı." + (f" Not: {note}" if note else ""))
    session.commit()
    return detail(session, app)


@router.post("/{app_id}/approval-document", response_model=ApplicationDetail, status_code=201)
def upload_approval_document(
    app_id: int,
    file: UploadFile = File(...),
    user: User = Depends(require_role(Role.KOMISYON)),
    session: Session = Depends(get_session),
):
    """Büronun imzaladığı okul onay belgesini öğrenciye iletir (PDF)."""
    app = get_app_for(session, app_id, user)
    if app.status not in (AppStatus.BUROYA_GONDERILDI, AppStatus.OKUL_ONAYI_VERILDI):
        raise HTTPException(status.HTTP_409_CONFLICT, "Onay belgesi yalnız büroya gönderilmiş başvuruya yüklenir.")
    doc = store_document(session, app, DocType.ONAY_BELGESI, file)
    transition(session, app, AppStatus.OKUL_ONAYI_VERILDI, user,
               f"Okul onay belgesi yüklendi (sürüm {doc.version}). Belgeyi firmaya gösterin; "
               "işe başlamadan e-Devlet'ten sigorta girişinizi kontrol edin.")
    session.commit()
    return detail(session, app)
