"""Dosya deposu: lokalde STORAGE_DIR klasörü, Vercel ve Render'da (kalıcı disk yok) özel Vercel Blob.

save() bir referans döndürür (dosya yolu ya da Blob adresi); veritabanında bu saklanır.
Blob çağrıları eşzamanlıdır: `async def` uçlardan değil, `def` uçlardan (iş parçacığı) çağrılmalı.
"""

from __future__ import annotations

from collections import OrderedDict
from pathlib import Path
from threading import Lock
from urllib.parse import quote

from fastapi import Response
from vercel.blob import sync as blob

from . import config


def _is_blob(ref: str) -> bool:
    return ref.startswith("https://")


# Blob'dan okunan son dosyalar. Adlar benzersiz, içerik hiç değişmez; başvuru ekranı aynı defteri hem sayfa
# sayısı hem önizleme için okuyor, her seferinde yeniden inmesin.
CACHE_BYTES = 48 * 1024 * 1024
_cache: OrderedDict[str, bytes] = OrderedDict()
_lock = Lock()


def _remember(ref: str, data: bytes) -> None:
    with _lock:
        _cache[ref] = data
        _cache.move_to_end(ref)
        while sum(map(len, _cache.values())) > CACHE_BYTES:
            _cache.popitem(last=False)


def save(name: str, data: bytes, content_type: str) -> str:
    """name: depo içindeki benzersiz yol, ör. "12/ab34.pdf"."""
    if config.USE_BLOB:
        ref = blob.put_blob(name, data, access="private", content_type=content_type).url
        _remember(ref, data)
        return ref
    path = config.STORAGE_DIR / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data)
    return str(path)


def read(ref: str) -> bytes:
    if _is_blob(ref):
        with _lock:
            data = _cache.get(ref)
        if data is None:
            data = blob.get_blob(ref, access="private").body
        _remember(ref, data)
        return data
    return Path(ref).read_bytes()


def delete(ref: str) -> None:
    if _is_blob(ref):
        blob.delete_blob(ref)
        with _lock:
            _cache.pop(ref, None)
    else:
        Path(ref).unlink(missing_ok=True)


def file_response(ref: str, filename: str, media_type: str) -> Response:
    """İndirme yanıtı; yetki kontrolü çağıranda. Blob özel olduğundan içerik sunucudan geçer."""
    return Response(read(ref), media_type=media_type, headers={
        "Content-Disposition": f"attachment; filename*=utf-8''{quote(filename, safe='')}",
        "X-Content-Type-Options": "nosniff",
    })
