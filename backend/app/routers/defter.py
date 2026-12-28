"""Adım 7: staj defteri, sicil fişi, final onay → danışman listesi."""

from __future__ import annotations

import io

from fastapi import APIRouter, BackgroundTasks, Depends, File, HTTPException, UploadFile, status
from fastapi.responses import StreamingResponse
from openpyxl import Workbook
from openpyxl.styles import Font
from openpyxl.utils import get_column_letter
from sqlmodel import Session, select

from .. import config, storage
from ..ai.defter import DefterSummarizer, get_summarizer, page_count, replace_pages
from ..auth import require_role
from ..db import get_session
from ..defter import latest_defter, open_revision, summarize, summarize_in_background
from ..models import AppStatus, Application, DefterRevision, Document, DocType, Role, StatusHistory, Transfer, User
from ..schemas import ApplicationDetail, DefterInfo, RevisionIn, TopluAktarIn, TopluAktarOut, TopluHata, TransferOut
from ..workflow import DEFTER_STAGE, SICIL_STAGE, transition
from .applications import detail, get_app_for, latest_documents, read_upload, run_task, save_document, store_document
from .office import excel_row

router = APIRouter(tags=["defter + final"])
ogrenci = require_role(Role.OGRENCI)
komisyon = require_role(Role.KOMISYON)


def _need_defter(session: Session, app: Application):
    doc = latest_defter(session, app.id)
    if doc is None:
        raise HTTPException(status.HTTP_409_CONFLICT, "Henüz staj defteri yüklenmedi.")
    return doc


@router.post("/applications/{app_id}/defter", response_model=ApplicationDetail, status_code=201)
def upload_defter(
    app_id: int,
    background: BackgroundTasks,
    file: UploadFile = File(...),
    user: User = Depends(ogrenci),
    session: Session = Depends(get_session),
    summarizer: DefterSummarizer = Depends(get_summarizer),
):
    """Taranmış defterin tamamı (ilk yükleme ya da baştan değiştirme)."""
    app = get_app_for(session, app_id, user)
    if app.status not in DEFTER_STAGE:
        raise HTTPException(status.HTTP_409_CONFLICT, "Defter okul onayı verildikten sonra, final onaydan önce yüklenir.")
    data = read_upload(file, DocType.DEFTER)
    try:
        n = page_count(data)
    except Exception:  # noqa: BLE001
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, "PDF okunamadı.") from None
    doc = save_document(session, app, DocType.DEFTER, data, file.filename, file.content_type)
    session.flush()
    rev = open_revision(session, app.id)
    if rev:
        rev.resolved_document_id = doc.id
        session.add(rev)
    transition(session, app, AppStatus.DEFTER_YUKLENDI, user, f"Staj defteri yüklendi (sürüm {doc.version}, {n} sayfa).")
    session.commit()
    run_task(background, summarize_in_background, doc.id, summarizer)
    return detail(session, app, user)


@router.post("/applications/{app_id}/defter/pages", response_model=ApplicationDetail, status_code=201)
def upload_defter_pages(
    app_id: int,
    background: BackgroundTasks,
    file: UploadFile = File(...),
    user: User = Depends(ogrenci),
    session: Session = Depends(get_session),
    summarizer: DefterSummarizer = Depends(get_summarizer),
):
    """Yalnız reddedilen sayfalar: PDF'te reddedilen sayfa sayısı kadar sayfa, aynı sırayla."""
    app = get_app_for(session, app_id, user)
    rev = open_revision(session, app.id)
    if app.status != AppStatus.DEFTER_DUZELTME_ISTENDI or rev is None:
        raise HTTPException(status.HTTP_409_CONFLICT, "Yeniden yüklenmesi istenen defter sayfası yok.")
    old = session.get(Document, rev.document_id)
    pages = [int(p) for p in rev.pages.split(",")]
    data = read_upload(file, DocType.DEFTER)
    try:
        merged = replace_pages(storage.read(old.stored_path), pages, data)
    except ValueError as e:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, str(e)) from None
    except Exception:  # noqa: BLE001
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, "PDF okunamadı.") from None
    if len(merged) > config.MAX_DEFTER_BYTES:
        raise HTTPException(status.HTTP_413_REQUEST_ENTITY_TOO_LARGE, "Birleşen defter çok büyük; sayfaları daha düşük çözünürlükte tarayın.")
    doc = save_document(session, app, DocType.DEFTER, merged, old.original_name, "application/pdf")
    session.flush()
    rev.resolved_document_id = doc.id
    session.add(rev)
    transition(session, app, AppStatus.DEFTER_YUKLENDI, user,
               f"Defterin {rev.pages.replace(',', ', ')}. sayfaları yeniden yüklendi (sürüm {doc.version}).")
    session.commit()
    run_task(background, summarize_in_background, doc.id, summarizer)
    return detail(session, app, user)


@router.post("/applications/{app_id}/defter/revision", response_model=ApplicationDetail)
def request_page_revision(app_id: int, body: RevisionIn, user: User = Depends(komisyon),
                          session: Session = Depends(get_session)):
    """Komisyon beğenmediği/eksik gördüğü sayfaları reddeder; öğrenci yalnız onları yeniden yükler."""
    app = get_app_for(session, app_id, user)
    if app.status != AppStatus.DEFTER_YUKLENDI:
        raise HTTPException(status.HTTP_409_CONFLICT, "Sayfa reddi yalnız incelemedeki deftere yapılır.")
    doc = _need_defter(session, app)
    n = page_count(storage.read(doc.stored_path))
    pages = sorted(set(body.sayfalar))
    bad = [p for p in pages if not 1 <= p <= n]
    if bad:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, f"Defter {n} sayfa; geçersiz sayfa: {bad}")
    note = body.aciklama.strip()
    if not note:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, "Öğrenciye açıklama yazın.")
    session.add(DefterRevision(application_id=app.id, document_id=doc.id, pages=",".join(map(str, pages)),
                               note=note, created_by=user.id))
    transition(session, app, AppStatus.DEFTER_DUZELTME_ISTENDI, user,
               f"Defter sayfaları kabul edilmedi: {', '.join(map(str, pages))}. Not: {note}")
    session.commit()
    return detail(session, app)


@router.post("/applications/{app_id}/defter/summary", response_model=DefterInfo)
def rerun_summary(app_id: int, user: User = Depends(komisyon), session: Session = Depends(get_session),
                  summarizer: DefterSummarizer = Depends(get_summarizer)):
    """Son defter sürümünün YZ özetini (yeniden) çıkarır."""
    app = get_app_for(session, app_id, user)
    summarize(session, _need_defter(session, app), summarizer)
    session.commit()
    return detail(session, app).defter


@router.post("/applications/{app_id}/sicil-fisi", response_model=ApplicationDetail, status_code=201)
def upload_sicil_fisi(app_id: int, file: UploadFile = File(...), user: User = Depends(ogrenci),
                      session: Session = Depends(get_session)):
    """Öğrenci, firmanın doldurduğu sicil fişinin taramasını yükler; komisyon final onaydan önce bakar."""
    app = get_app_for(session, app_id, user)
    if app.status not in SICIL_STAGE:
        raise HTTPException(status.HTTP_409_CONFLICT, "Sicil fişi okul onayından sonra, final onaydan önce yüklenir.")
    doc = store_document(session, app, DocType.SICIL_FISI, file)
    session.add(StatusHistory(application_id=app.id, old_status=app.status, new_status=app.status,
                              actor_id=user.id, note=f"Sicil fişi yüklendi (sürüm {doc.version})."))
    session.commit()
    return detail(session, app, user)


@router.post("/applications/{app_id}/defter/accept", response_model=ApplicationDetail)
def accept_defter(app_id: int, user: User = Depends(komisyon), session: Session = Depends(get_session)):
    """Komisyon defteri inceledi, eksik sayfa yok: "Defteri kabul et"."""
    app = get_app_for(session, app_id, user)
    if app.status != AppStatus.DEFTER_YUKLENDI:
        raise HTTPException(status.HTTP_409_CONFLICT, "Yalnız incelemedeki (yüklenmiş) defter kabul edilir.")
    doc = _need_defter(session, app)
    transition(session, app, AppStatus.DEFTER_KABUL_EDILDI, user, f"Staj defteri kabul edildi (sürüm {doc.version}).")
    session.commit()
    return detail(session, app)


def _complete_one(session: Session, app: Application, user: User) -> None:
    if app.status == AppStatus.DEFTER_YUKLENDI:
        raise HTTPException(status.HTTP_409_CONFLICT, "Final onaydan önce defteri kabul edin.")
    if app.status != AppStatus.DEFTER_KABUL_EDILDI:
        raise HTTPException(status.HTTP_409_CONFLICT, "Final onay için defter yüklenmiş ve kabul edilmiş olmalı.")
    _need_defter(session, app)
    if DocType.SICIL_FISI not in latest_documents(session, app.id):
        raise HTTPException(status.HTTP_409_CONFLICT, "Öğrenci henüz sicil fişini yüklemedi.")
    r = excel_row(session, app)
    session.add(Transfer(application_id=app.id, ogrenci_no=r.ogrenci_no, ad_soyad=r.ad_soyad, donem=r.donem,
                         firma=r.firma, baslama=r.baslama, bitis=r.bitis, created_by=user.id))
    transition(session, app, AppStatus.TAMAMLANDI, user, "Staj komisyonca tamamlandı; danışman listesine aktarıldı.")


@router.post("/applications/{app_id}/complete", response_model=ApplicationDetail)
def complete(app_id: int, user: User = Depends(komisyon), session: Session = Depends(get_session)):
    """Final onay + "Aktar": öğrenci danışman listesine geçer, staj tamamlandı bildirimi gider."""
    app = get_app_for(session, app_id, user)
    _complete_one(session, app, user)
    session.commit()
    return detail(session, app)


@router.post("/transfers/batch", response_model=TopluAktarOut)
def complete_batch(body: TopluAktarIn, user: User = Depends(komisyon), session: Session = Depends(get_session)):
    """Toplu aktarım: seçilen başvuruların her biri ayrı denenir; hazır olmayanlar nedeniyle döner."""
    tamam: list[int] = []
    hatali: list[TopluHata] = []
    for app_id in dict.fromkeys(body.application_ids):
        try:
            app = get_app_for(session, app_id, user)
            _complete_one(session, app, user)
            session.commit()
            tamam.append(app_id)
        except HTTPException as e:
            session.rollback()
            hatali.append(TopluHata(application_id=app_id, neden=str(e.detail)))
    return TopluAktarOut(tamamlanan=tamam, hatali=hatali)


# --- Danışman listesi ----------------------------------------------------------

def _viewer(user: User = Depends(require_role(Role.DANISMAN, Role.KOMISYON))) -> User:
    return user


def transfers(session: Session, donem: str | None) -> list[Transfer]:
    q = select(Transfer).order_by(Transfer.created_at.desc())
    if donem:
        q = q.where(Transfer.donem == donem)
    return list(session.exec(q).all())


@router.get("/transfers", response_model=list[TransferOut])
def list_transfers(donem: str | None = None, _: User = Depends(_viewer), session: Session = Depends(get_session)):
    """Tüm danışmanların ortak listesi: OBS'ye not girişi için."""
    return transfers(session, donem)


TRANSFER_COLUMNS = ["Sıra", "Öğrenci No", "Ad Soyad", "Dönem", "Firma", "Başlama Tarihi", "Bitiş Tarihi",
                    "Aktarım Tarihi"]


@router.get("/transfers.xlsx")
def export_transfers(donem: str | None = None, _: User = Depends(_viewer), session: Session = Depends(get_session)):
    wb = Workbook()
    ws = wb.active
    ws.title = "Tamamlanan Stajlar"
    ws.append(TRANSFER_COLUMNS)
    for c in ws[1]:
        c.font = Font(bold=True)
    for i, t in enumerate(transfers(session, donem), 1):
        ws.append([i, t.ogrenci_no, t.ad_soyad, t.donem, t.firma, t.baslama, t.bitis, f"{t.created_at:%d.%m.%Y}"])
    for idx, name in enumerate(TRANSFER_COLUMNS, 1):
        width = max([len(name)] + [len(str(ws.cell(row=k, column=idx).value or "")) for k in range(2, ws.max_row + 1)])
        ws.column_dimensions[get_column_letter(idx)].width = min(width + 2, 50)
    ws.freeze_panes = "A2"
    buf = io.BytesIO()
    wb.save(buf)
    buf.seek(0)
    return StreamingResponse(
        buf, media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": 'attachment; filename="tamamlanan-stajlar.xlsx"'},
    )
