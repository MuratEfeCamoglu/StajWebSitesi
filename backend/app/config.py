"""Ayarlar: ortam değişkenlerinden okunur, yoksa lokal varsayılanlar."""

import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent

DATABASE_URL = os.getenv("STAJ_DATABASE_URL", f"sqlite:///{BASE_DIR / 'staj.db'}")
STORAGE_DIR = Path(os.getenv("STAJ_STORAGE_DIR", BASE_DIR / "storage"))
CORS_ORIGINS = os.getenv("STAJ_CORS_ORIGINS", "http://localhost:3000,http://127.0.0.1:3000").split(",")
MAX_UPLOAD_BYTES = int(os.getenv("STAJ_MAX_UPLOAD_MB", "10")) * 1024 * 1024


def ai_auto() -> bool:
    """EK-1 yüklenince YZ ön denetimi arka planda kendiliğinden çalışsın mı? (STAJ_AI_AUTO=0 kapatır)"""
    return os.getenv("STAJ_AI_AUTO", "1") != "0"
