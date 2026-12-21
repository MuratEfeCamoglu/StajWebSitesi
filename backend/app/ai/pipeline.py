"""YZ ön denetimi: PDF → sayfa görüntüleri → VLM → kod kuralları + model kuralları = 25 madde."""

from __future__ import annotations

import hashlib
from dataclasses import asdict, dataclass
from datetime import date

from ..audit import AuditContext, EK1Fields, RuleResult, evaluate_all
from .extractor import ExtractionError, Extractor
from .model_rules import PdfFindings, evaluate_model_rules, inspect_boxes
from .pdf import embedded_images, render_pages
from .schema import EK1Extraction


@dataclass
class AIAuditResult:
    fields: EK1Fields
    extraction: EK1Extraction
    pdf: PdfFindings
    results: list[RuleResult]

    def to_json_dict(self) -> dict:
        return {
            "alanlar": asdict(self.fields),
            "model": self.extraction.model_dump(mode="json"),
            "pdf": {
                "taranmis": self.pdf.scanned,
                "yapistirilmis_resimler": {
                    "kase": [asdict(i) for i in self.pdf.kase.pasted],
                    "yetkili_imza": [asdict(i) for i in self.pdf.yetkili_imza.pasted],
                    "ogrenci_imza": [asdict(i) for i in self.pdf.ogrenci_imza.pasted],
                },
            },
        }


def run_ai_audit(pdf_bytes: bytes, upload_date: date, extractor: Extractor) -> AIAuditResult:
    try:
        pages = render_pages(pdf_bytes)
        images = embedded_images(pdf_bytes)
    except Exception as e:  # noqa: BLE001 - bozuk/şifreli PDF
        raise ExtractionError(f"PDF okunamadı: {e}") from e
    if not pages:
        raise ExtractionError("PDF'te sayfa yok.")
    extraction = extractor.extract(pages, hashlib.sha256(pdf_bytes).hexdigest())
    fields = EK1Fields(**extraction.alanlar.model_dump())
    findings = inspect_boxes(extraction, pages, images)
    results = evaluate_all(fields, AuditContext(upload_date=upload_date)) + evaluate_model_rules(extraction, findings)
    results.sort(key=lambda r: r.rule_no)
    return AIAuditResult(fields, extraction, findings, results)
