"""Ayarlar: ortam değişkenlerinden okunur, yoksa lokal varsayılanlar."""

import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent

DATABASE_URL = os.getenv("STAJ_DATABASE_URL", f"sqlite:///{BASE_DIR / 'staj.db'}")
STORAGE_DIR = Path(os.getenv("STAJ_STORAGE_DIR", BASE_DIR / "storage"))
MAX_UPLOAD_BYTES = int(os.getenv("STAJ_MAX_UPLOAD_MB", "10")) * 1024 * 1024
