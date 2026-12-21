"""Herkese açık staj bilgi sayfası: kurallar, SSS, takvim, resmî belgeler. Giriş gerekmez."""

from __future__ import annotations

import re

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import FileResponse
from pydantic import BaseModel
from sqlmodel import Session

from ..ai.chat import DATA_DIR, calendar_text, parse_sss
from ..db import get_session
from .chat import approved_sss

router = APIRouter(prefix="/bilgi", tags=["bilgi (herkese açık)"])
KAYNAK = DATA_DIR.parent / "kaynak"


class Belge(BaseModel):
    dosya: str
    ad: str
    kaynak: str


class SSS(BaseModel):
    soru: str
    yanit: str


class BilgiOut(BaseModel):
    yonerge: str        # markdown
    sss: list[SSS]
    takvim: str
    belgeler: list[Belge]


def belgeler() -> list[Belge]:
    """kaynak/README.md tablosu: | dosya | ad | url |"""
    rows = re.findall(r"^\| (\S+\.(?:pdf|docx|xlsx)) \| (.+?) \| (\S+) \|$",
                      (KAYNAK / "README.md").read_text(encoding="utf-8"), flags=re.M)
    return [Belge(dosya=d, ad=a, kaynak=k) for d, a, k in rows if (KAYNAK / d).is_file()]


@router.get("", response_model=BilgiOut)
def bilgi(session: Session = Depends(get_session)):
    sss = parse_sss((DATA_DIR / "sss.md").read_text(encoding="utf-8")) + approved_sss(session)
    return BilgiOut(yonerge=(DATA_DIR / "yonerge.md").read_text(encoding="utf-8"),
                    sss=[SSS(soru=s, yanit=c) for s, c in sss], takvim=calendar_text(), belgeler=belgeler())


@router.get("/belge/{dosya}")
def belge(dosya: str):
    if dosya not in {b.dosya for b in belgeler()}:  # yalnız listedeki dosyalar; yol geçişi yok
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Belge bulunamadı.")
    return FileResponse(KAYNAK / dosya, filename=dosya)
