from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI
from fastapi.middleware.cors import CORSMiddleware

from . import config
from .db import init_db
from .kaynak import load_calendar
from .routers import applications, auth, ayarlar, bilgi, chat, defter, demo, formlar, notifications, office, panel


@asynccontextmanager
async def lifespan(_: FastAPI):
    init_db()
    yield


app = FastAPI(
    title="Dijital Staj Otomasyonu",
    description="Ders projesi — yalnız sahte verilerle kullanın.",
    version="0.8.0",
    lifespan=lifespan,
    root_path="/api" if config.ON_VERCEL else "",  # vercel.json: /api/* bu servise öneki silinmeden gelir
    # Vercel'de birden çok kopya çalışır: takvim bellekte değil, her istekte veritabanından tazelenir.
    dependencies=[Depends(load_calendar)] if config.ON_VERCEL else [],
)
app.add_middleware(CORSMiddleware, allow_origins=config.CORS_ORIGINS, allow_methods=["*"], allow_headers=["*"])
app.include_router(auth.router)
app.include_router(applications.router)
app.include_router(formlar.router)
app.include_router(demo.router)
app.include_router(demo.sifirla_router)
app.include_router(office.router)
app.include_router(notifications.router)
app.include_router(defter.router)
app.include_router(chat.router)
app.include_router(bilgi.router)
app.include_router(panel.router)
app.include_router(ayarlar.router)


@app.get("/health", tags=["sistem"])
def health():
    return {"ok": True}
