from contextlib import asynccontextmanager

from fastapi import FastAPI

from .db import init_db
from .routers import applications, auth


@asynccontextmanager
async def lifespan(_: FastAPI):
    init_db()
    yield


app = FastAPI(
    title="Dijital Staj Otomasyonu",
    description="Ders projesi — yalnız sahte verilerle kullanın.",
    version="0.2.0",
    lifespan=lifespan,
)
app.include_router(auth.router)
app.include_router(applications.router)


@app.get("/health", tags=["sistem"])
def health():
    return {"ok": True}
