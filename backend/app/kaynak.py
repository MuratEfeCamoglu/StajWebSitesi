"""Komisyonun Ayarlar sayfasından değiştirebildiği yapılandırmalar.

- Chatbot kaynakları (yönerge, SSS, bölümün soru-cevapları): Setting tablosunda saklanırsa onlar, yoksa data/chat altındaki dosyalar.
- Yaz stajı dönemleri (akademik takvim): Setting "takvim" (JSON) varsayılan takvimin üzerine yazılır.
"""

from __future__ import annotations

import json
from datetime import date
from pathlib import Path

from sqlmodel import Session

from .audit import calendar
from .db import engine
from .models import Setting, now

CHAT_DIR = Path(__file__).resolve().parents[1] / "data" / "chat"
KAYNAKLAR = {"yonerge": "yonerge.md", "sss": "sss.md", "soru_cevap": "soru_cevap.md"}
TAKVIM_KEY = "takvim"


def _get(key: str) -> str | None:
    with Session(engine) as s:
        row = s.get(Setting, key)
        return row.value if row else None


def _put(session: Session, key: str, value: str | None) -> None:
    row = session.get(Setting, key)
    if value is None:
        if row:
            session.delete(row)
        return
    row = row or Setting(key=key, value=value)
    row.value, row.updated_at = value, now()
    session.add(row)


def kaynak_default(name: str) -> str:
    return (CHAT_DIR / KAYNAKLAR[name]).read_text(encoding="utf-8")


def kaynak(name: str) -> str:
    """Chatbot'un ve bilgi sayfasının kullandığı güncel metin."""
    return _get(f"kaynak_{name}") or kaynak_default(name)


def kaynak_ozel_mi(name: str) -> bool:
    return _get(f"kaynak_{name}") is not None


def set_kaynak(session: Session, name: str, text: str | None) -> None:
    """text=None: varsayılan dosyaya dön."""
    _put(session, f"kaynak_{name}", text)


def _parse(rows: list[dict]) -> dict[str, calendar.SummerWindow]:
    out = {}
    for r in rows:
        guz = r.get("guz_baslangic")
        out[r["egitim_yili"]] = calendar.SummerWindow(
            r["egitim_yili"], date.fromisoformat(r["butunleme_bitis"]), date.fromisoformat(guz) if guz else None)
    return out


def load_calendar() -> None:
    raw = _get(TAKVIM_KEY)
    calendar.set_overrides(_parse(json.loads(raw)) if raw else {})


def set_calendar(session: Session, windows: list[calendar.SummerWindow]) -> None:
    rows = [{"egitim_yili": w.egitim_yili, "butunleme_bitis": w.butunleme_bitis.isoformat(),
             "guz_baslangic": w.guz_baslangic.isoformat() if w.guz_baslangic else None} for w in windows]
    _put(session, TAKVIM_KEY, json.dumps(rows) if rows else None)
    calendar.set_overrides({w.egitim_yili: w for w in windows})
