"""Staj bürosu gönderimi: onaylı başvurulardan Excel üretme + e-posta."""

from __future__ import annotations

import io
import smtplib
import uuid
from dataclasses import dataclass
from datetime import datetime
from email.message import EmailMessage
from html import escape
from pathlib import Path

import pymupdf
from openpyxl import Workbook
from openpyxl.styles import Font
from openpyxl.utils import get_column_letter

from . import config

XLSX_MIME = ("application", "vnd.openxmlformats-officedocument.spreadsheetml.sheet")

COLUMNS = [
    "Sıra", "Öğrenci No", "Ad Soyad", "T.C. Kimlik No", "Dönem", "Ücretli",
    "Firma", "Başlama Tarihi", "Bitiş Tarihi", "Staj Gün Sayısı", "Öğrenci E-posta",
]


@dataclass
class Row:
    ogrenci_no: str
    ad_soyad: str
    tc_kimlik: str
    donem: str
    ucretli: bool
    firma: str
    baslama: str
    bitis: str
    gun: str
    eposta: str


def build_demo_approval(row: Row) -> bytes:
    """Demo modunda büronun yerine geçen temsilî onay belgesi (imzasız, resmî değil)."""
    def e(value: str) -> str:
        return escape(value or "-")

    with pymupdf.open() as doc:
        page = doc.new_page()
        page.insert_htmlbox(page.rect + (60, 60, -60, -60), (
            "<h2>Okul Onay Belgesi (DEMO)</h2>"
            "<p><b>Temsilî belgedir; resmî geçerliliği yoktur, imza içermez.</b></p>"
            f"<p>Öğrenci: {e(row.ad_soyad)} ({e(row.ogrenci_no)})</p>"
            f"<p>Firma: {e(row.firma)}</p>"
            f"<p>Staj tarihleri: {e(row.baslama)} – {e(row.bitis)}</p>"
        ))
        return doc.tobytes()


def build_excel(rows: list[Row]) -> bytes:
    wb = Workbook()
    ws = wb.active
    ws.title = "Onaylı Stajlar"
    ws.append(COLUMNS)
    for c in ws[1]:
        c.font = Font(bold=True)
    for i, r in enumerate(rows, 1):
        ws.append([i, r.ogrenci_no, r.ad_soyad, r.tc_kimlik, r.donem, "Evet" if r.ucretli else "Hayır",
                   r.firma, r.baslama, r.bitis, r.gun, r.eposta])
    for idx, name in enumerate(COLUMNS, 1):
        width = max([len(name)] + [len(str(ws.cell(row=k, column=idx).value or "")) for k in range(2, ws.max_row + 1)])
        ws.column_dimensions[get_column_letter(idx)].width = min(width + 2, 50)
    ws.freeze_panes = "A2"
    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()


class MailError(Exception):
    pass


def send_mail(to: str, subject: str, body: str, attachment: tuple[str, bytes] | None = None) -> str:
    """İletiyi gönderir; SMTP ayarı yoksa outbox klasörüne .eml yazar. Teslim yolunu döndürür."""
    msg = EmailMessage()
    msg["From"] = config.MAIL_FROM
    msg["To"] = to
    msg["Subject"] = subject
    msg.set_content(body)
    if attachment:
        name, data = attachment
        msg.add_attachment(data, maintype=XLSX_MIME[0], subtype=XLSX_MIME[1], filename=name)

    if not config.SMTP_HOST:
        outbox = Path(config.STORAGE_DIR) / "outbox"
        outbox.mkdir(parents=True, exist_ok=True)
        path = outbox / f"{datetime.now():%Y%m%d-%H%M%S}-{uuid.uuid4().hex[:6]}.eml"
        path.write_bytes(bytes(msg))
        print(f"[e-posta] SMTP ayarı yok; ileti kaydedildi: {path} (alıcı: {to}, konu: {subject})")
        return "dosya"
    try:
        with smtplib.SMTP(config.SMTP_HOST, config.SMTP_PORT, timeout=20) as s:
            if config.SMTP_STARTTLS:
                s.starttls()
            if config.SMTP_USER:
                s.login(config.SMTP_USER, config.SMTP_PASSWORD)
            s.send_message(msg)
    except (OSError, smtplib.SMTPException) as e:
        raise MailError(f"E-posta gönderilemedi: {e}") from e
    return "smtp"
