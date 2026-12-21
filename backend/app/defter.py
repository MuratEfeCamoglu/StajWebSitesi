"""Defter aşaması yardımcıları: özet kaydı, sayfa ret talepleri, detay çıktısı (Adım 7)."""

from __future__ import annotations

import json
from pathlib import Path

from sqlmodel import Session, select

from .ai import ExtractionError
from .ai.defter import DefterSummarizer, page_count
from .models import DefterRevision, DefterSummary, Document, DocType
from .schemas import DefterInfo, DefterRevisionOut, DefterSummaryOut, SayfaNotuOut


def latest_defter(session: Session, app_id: int) -> Document | None:
    return session.exec(select(Document).where(Document.application_id == app_id, Document.doc_type == DocType.DEFTER)
                        .order_by(Document.version.desc())).first()


def open_revision(session: Session, app_id: int) -> DefterRevision | None:
    return session.exec(select(DefterRevision).where(DefterRevision.application_id == app_id,
                                                     DefterRevision.resolved_document_id.is_(None))
                        .order_by(DefterRevision.id.desc())).first()


def parse_pages(s: str) -> list[int]:
    return [int(p) for p in s.split(",") if p]


def revision_out(r: DefterRevision) -> DefterRevisionOut:
    return DefterRevisionOut(id=r.id, document_id=r.document_id, sayfalar=parse_pages(r.pages), aciklama=r.note,
                             created_at=r.created_at, resolved_document_id=r.resolved_document_id)


def summary_out(row: DefterSummary) -> DefterSummaryOut:
    data = json.loads(row.summary_json) if row.summary_json else {}
    return DefterSummaryOut(source=row.source, created_at=row.created_at, error=row.error,
                            genel_ozet=data.get("genel_ozet"),
                            sayfalar=[SayfaNotuOut(**p) for p in data.get("sayfalar", [])])


def defter_info(session: Session, app_id: int) -> DefterInfo | None:
    doc = latest_defter(session, app_id)
    if doc is None:
        return None
    summary = session.exec(select(DefterSummary).where(DefterSummary.document_id == doc.id)
                           .order_by(DefterSummary.id.desc())).first()
    revs = session.exec(select(DefterRevision).where(DefterRevision.application_id == app_id)
                        .order_by(DefterRevision.id)).all()
    acik = next((r for r in reversed(revs) if r.resolved_document_id is None), None)
    return DefterInfo(
        document_id=doc.id, version=doc.version, sayfa_sayisi=page_count(Path(doc.stored_path).read_bytes()),
        ozet=summary_out(summary) if summary else None,
        acik_talep=revision_out(acik) if acik else None,
        talepler=[revision_out(r) for r in revs],
    )


def summarize(session: Session, doc: Document, summarizer: DefterSummarizer) -> DefterSummary:
    """Özeti çıkarır ve kaydeder (hata da kaydedilir; commit çağırana kalır)."""
    row = DefterSummary(document_id=doc.id, source=summarizer.name)
    try:
        row.summary_json = summarizer.summarize(Path(doc.stored_path).read_bytes()).model_dump_json()
    except ExtractionError as e:
        row.error = str(e)
    except Exception as e:  # noqa: BLE001 - özet hatası yüklemeyi bozmamalı
        row.error = f"{type(e).__name__}: {e}"
    session.add(row)
    return row


def summarize_in_background(doc_id: int, summarizer: DefterSummarizer) -> None:
    from .db import engine

    with Session(engine) as session:
        doc = session.get(Document, doc_id)
        if doc is None or latest_defter(session, doc.application_id) != doc:
            return  # bu arada yeni sürüm yüklendi
        summarize(session, doc, summarizer)
        session.commit()
