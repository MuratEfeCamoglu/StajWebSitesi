"""PDF işlemleri (PyMuPDF): sayfa görüntüsü üretme + gömülü resim incelemesi.

Madde 19, 20, 22'deki "resim olarak yapıştırılmamış" koşulunun PDF tarafı:
imza/kaşe kutusunun üstüne düşen *küçük* gömülü bir resim varsa yapıştırılmıştır.
Sayfanın tamamını kaplayan resim taranmış belgedir; ondan bir şey çıkmaz.
"""

from __future__ import annotations

import hashlib
import math
from dataclasses import dataclass

import pymupdf

# Claude 4.7+ yüksek çözünürlük sınırları (uzun kenar, görsel token).
MAX_EDGE = 2576
MAX_TOKENS = 4784
FULL_PAGE_RATIO = 0.5  # sayfanın yarısından büyük resim = tarama


def resized_size(width: int, height: int, max_edge: int = MAX_EDGE, max_tokens: int = MAX_TOKENS) -> tuple[int, int]:
    """API'nin görüntüyü küçülteceği boyut; önceden bu boyuta getirince koordinatlar birebir tutar."""

    def fits(w: int, h: int) -> bool:
        return (math.ceil(w / 28) * 28 <= max_edge and math.ceil(h / 28) * 28 <= max_edge
                and math.ceil(w / 28) * math.ceil(h / 28) <= max_tokens)

    if fits(width, height):
        return width, height
    if height > width:
        h, w = resized_size(height, width, max_edge, max_tokens)
        return w, h
    aspect = width / height
    lo, hi = 1, width
    while lo + 1 < hi:
        mid = (lo + hi) // 2
        if fits(mid, max(round(mid / aspect), 1)):
            lo = mid
        else:
            hi = mid
    return lo, max(round(lo / aspect), 1)


@dataclass
class PageImage:
    png: bytes
    width: int   # piksel
    height: int
    scale: float  # piksel / PDF noktası


@dataclass
class EmbeddedImage:
    page: int  # 1'den başlar
    bbox: tuple[float, float, float, float]  # PDF noktası
    sha256: str
    full_page: bool


def render_pages(pdf: bytes, max_pages: int = 2) -> list[PageImage]:
    out = []
    with pymupdf.open(stream=pdf, filetype="pdf") as doc:
        for page in list(doc)[:max_pages]:
            r = page.rect
            # 200 dpi hedefle, sonra API sınırına sığdır.
            w, h = resized_size(round(r.width * 200 / 72), round(r.height * 200 / 72))
            scale = w / r.width
            pix = page.get_pixmap(matrix=pymupdf.Matrix(scale, h / r.height), alpha=False)
            out.append(PageImage(png=pix.tobytes("png"), width=pix.width, height=pix.height, scale=scale))
    return out


def embedded_images(pdf: bytes) -> list[EmbeddedImage]:
    out = []
    with pymupdf.open(stream=pdf, filetype="pdf") as doc:
        for pno, page in enumerate(doc, start=1):
            page_area = page.rect.width * page.rect.height
            for info in page.get_image_info(hashes=True, xrefs=True):
                x0, y0, x1, y1 = info["bbox"]
                area = max(0.0, x1 - x0) * max(0.0, y1 - y0)
                digest = info.get("digest")
                sha = hashlib.sha256(digest).hexdigest() if digest else ""
                out.append(EmbeddedImage(page=pno, bbox=(x0, y0, x1, y1), sha256=sha,
                                         full_page=area >= FULL_PAGE_RATIO * page_area))
    return out


def pixel_box_to_points(box, page_img: PageImage) -> tuple[float, float, float, float]:
    s = page_img.scale
    return (box.x0 / s, box.y0 / s, box.x1 / s, box.y1 / s)


def overlaps(a: tuple[float, float, float, float], b: tuple[float, float, float, float], min_ratio: float = 0.3) -> bool:
    """`a` resminin alanının en az `min_ratio` kadarı `b` kutusunun içinde mi?"""
    ix = max(0.0, min(a[2], b[2]) - max(a[0], b[0]))
    iy = max(0.0, min(a[3], b[3]) - max(a[1], b[1]))
    area = max(1e-6, (a[2] - a[0]) * (a[3] - a[1]))
    return ix * iy / area >= min_ratio
