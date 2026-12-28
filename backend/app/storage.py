"""Dosya deposu: lokalde STORAGE_DIR klasörü, Vercel ve Render'da (kalıcı disk yok) özel Vercel Blob.

save() bir referans döndürür (dosya yolu ya da Blob adresi); veritabanında bu saklanır.
Blob çağrıları eşzamanlıdır: `async def` uçlardan değil, `def` uçlardan (iş parçacığı) çağrılmalı.
"""

from __future__ import annotations

from pathlib import Path
from urllib.parse import quote

from fastapi import Response
from vercel.blob import sync as blob

from . import config


def _is_blob(ref: str) -> bool:
    return ref.startswith("https://")


def save(name: str, data: bytes, content_type: str) -> str:
    """name: depo içindeki benzersiz yol, ör. "12/ab34.pdf"."""
    if config.USE_BLOB:
        return blob.put_blob(name, data, access="private", content_type=content_type).url
    path = config.STORAGE_DIR / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data)
    return str(path)


def read(ref: str) -> bytes:
    if _is_blob(ref):
        return blob.get_blob(ref, access="private").body
    return Path(ref).read_bytes()


def delete(ref: str) -> None:
    if _is_blob(ref):
        blob.delete_blob(ref)
    else:
        Path(ref).unlink(missing_ok=True)


def file_response(ref: str, filename: str, media_type: str) -> Response:
    """İndirme yanıtı; yetki kontrolü çağıranda. Blob özel olduğundan içerik sunucudan geçer."""
    return Response(read(ref), media_type=media_type, headers={
        "Content-Disposition": f"attachment; filename*=utf-8''{quote(filename, safe='')}",
        "X-Content-Type-Options": "nosniff",
    })
