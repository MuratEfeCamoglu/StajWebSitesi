"""Ayarlar: ortam değişkenlerinden okunur, yoksa lokal varsayılanlar."""

import os
from datetime import date
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent

ON_VERCEL = bool(os.getenv("VERCEL"))  # Vercel çalışma ortamında kendiliğinden tanımlı


def _db_url(url: str) -> str:
    """Neon/Vercel "postgres://" verir; SQLAlchemy sürücü adını ister (psycopg 3)."""
    for prefix in ("postgres://", "postgresql://"):
        if url.startswith(prefix):
            return "postgresql+psycopg://" + url.removeprefix(prefix)
    return url


# DATABASE_URL: Vercel'e Postgres (Neon) bağlanınca kendiliğinden eklenir.
DATABASE_URL = _db_url(os.getenv("STAJ_DATABASE_URL") or os.getenv("DATABASE_URL")
                       or f"sqlite:///{BASE_DIR / 'staj.db'}")
# Vercel'de yalnız /tmp yazılabilir ve kalıcı değildir: belgeler Blob'a gider, /tmp'de yalnız demo outbox kalır.
STORAGE_DIR = Path(os.getenv("STAJ_STORAGE_DIR", "/tmp/staj" if ON_VERCEL else BASE_DIR / "storage"))
# Render gibi kalıcı diski olmayan yerlerde de Blob: BLOB_READ_WRITE_TOKEN verilince açılır.
USE_BLOB = ON_VERCEL or bool(os.getenv("BLOB_READ_WRITE_TOKEN"))
# Vercel yanıt dönünce fonksiyonu durdurabilir: YZ denetimi ve defter özeti yanıttan önce tamamlanır.
INLINE_TASKS = ON_VERCEL
# Tarayıcı Origin başlığını sondaki "/" olmadan gönderir; panelden yapıştırılan adresteki "/" ve boşluk atılır.
CORS_ORIGINS = [o.strip().rstrip("/") for o in
                os.getenv("STAJ_CORS_ORIGINS", "http://localhost:3000,http://127.0.0.1:3000").split(",")]
# E-posta: STAJ_SMTP_HOST yoksa iletiler STORAGE_DIR/outbox altına .eml olarak yazılır.
SMTP_HOST = os.getenv("STAJ_SMTP_HOST", "")
SMTP_PORT = int(os.getenv("STAJ_SMTP_PORT", "587"))
SMTP_USER = os.getenv("STAJ_SMTP_USER", "")
SMTP_PASSWORD = os.getenv("STAJ_SMTP_PASSWORD", "")
SMTP_STARTTLS = os.getenv("STAJ_SMTP_STARTTLS", "1") != "0"
MAIL_FROM = os.getenv("STAJ_MAIL_FROM", "staj-otomasyonu@localhost")
# Telegram: STAJ_TELEGRAM_BOT_TOKEN yoksa mesajlar STORAGE_DIR/outbox/telegram altına .txt olarak yazılır.
TELEGRAM_BOT_TOKEN = os.getenv("STAJ_TELEGRAM_BOT_TOKEN", "")
TELEGRAM_API_URL = os.getenv("STAJ_TELEGRAM_API_URL", "https://api.telegram.org").rstrip("/")
# Bildirimler commit sonrası ayrı iş parçacığında gönderilir; testlerde STAJ_NOTIFY_SYNC=1 ile hemen.
NOTIFY_SYNC = os.getenv("STAJ_NOTIFY_SYNC", "1" if ON_VERCEL else "0") == "1"
# Vercel istek/yanıt gövdesini 4,5 MB ile sınırlar.
MAX_UPLOAD_BYTES = int(os.getenv("STAJ_MAX_UPLOAD_MB", "4" if ON_VERCEL else "10")) * 1024 * 1024
MAX_DEFTER_BYTES = int(os.getenv("STAJ_MAX_DEFTER_MB", "4" if ON_VERCEL else "30")) * 1024 * 1024  # ~20 sayfalık tarama


def ai_auto() -> bool:
    """EK-1 yüklenince YZ ön denetimi arka planda kendiliğinden çalışsın mı? (STAJ_AI_AUTO=0 kapatır)"""
    return os.getenv("STAJ_AI_AUTO", "1") != "0"


def demo_buro() -> bool:
    """STAJ_DEMO_BURO=1: büroya gönderilen başvuru hemen onaylanır (temsilî onay belgesiyle); yalnız sunum için."""
    return os.getenv("STAJ_DEMO_BURO", "0") == "1"


def audit_date(uploaded: date) -> date:
    """Denetimde kullanılan yükleme tarihi. STAJ_DEMO_TODAY=YYYY-MM-DD sahte EK-1'lerle sunum içindir
    (21. madde: belge staj başlangıcından 20 gün önce yüklenmeli; sahte belgelerin stajı 02.08.2027'de başlar)."""
    demo = os.getenv("STAJ_DEMO_TODAY", "")
    return date.fromisoformat(demo) if demo else uploaded
