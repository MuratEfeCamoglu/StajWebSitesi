"""VLM'in EK-1 sayfalarından döndürdüğü yapılandırılmış çıktı.

Alanlar `EK1Fields` ile birebir aynıdır (kod kuralları bunlarla çalışır);
ek olarak modelle karar verilen maddeler ve imza/kaşe kutularının yerleri istenir.
"""

from __future__ import annotations

from dataclasses import fields as dc_fields
from enum import Enum
from typing import Any

from pydantic import BaseModel, ConfigDict, create_model

from ..audit import EK1Fields


class Strict(BaseModel):
    model_config = ConfigDict(extra="forbid")


# EK1Fields'teki her alan: zorunlu ama null olabilir (okunamadı / boş).
FormFields: type[Strict] = create_model(
    "FormFields",
    __base__=Strict,
    **{f.name: (str | None, ...) for f in dc_fields(EK1Fields)},
)


class Karar(str, Enum):
    DOGRU = "doğru"
    YANLIS = "yanlış"
    BELIRSIZ = "belirsiz"


class EvetHayir(str, Enum):
    EVET = "evet"
    HAYIR = "hayır"
    BELIRSIZ = "belirsiz"


class ModelKarari(Strict):
    karar: Karar
    gerekce: str


class BaslikKutusu(Strict):
    """Sağ üstteki form başlık kutusu (madde 25)."""

    dokuman_no: str | None
    ilk_yayin_tarihi: str | None
    revizyon_tarihi: str | None
    revizyon_no: str | None
    sayfa_no: str | None


class Kutu(Strict):
    """Sayfa görüntüsünde piksel cinsinden dikdörtgen (sol üst köşe 0,0)."""

    sayfa: int  # 1'den başlar
    x0: int
    y0: int
    x1: int
    y1: int


class IslakIsaret(Strict):
    """İmza ya da kaşe için görsel inceleme (madde 19, 20, 22)."""

    var: bool
    islak: EvetHayir
    resim_gibi_yapistirilmis: EvetHayir  # düz renk zemin, keskin kenar, farklı çözünürlük
    gerekce: str
    konum: Kutu | None  # işaretin kendi yeri (aynı kutudaki imza ile kaşeyi ayırmak için)


class EK1Extraction(Strict):
    alanlar: FormFields  # type: ignore[valid-type]
    kural_0_belge_turu: ModelKarari
    kural_9_calisan_sayisi: ModelKarari
    kural_10_muhendis_sayisi: ModelKarari
    kural_25_baslik_kutusu: ModelKarari
    baslik_kutusu: BaslikKutusu
    yetkili_kase: IslakIsaret  # madde 19
    yetkili_imza: IslakIsaret  # madde 20
    ogrenci_imza: IslakIsaret  # madde 22
    imza_kase_kutusu: Kutu | None  # işveren/yetkili "İmza/Kaşe" kutusu
    ogrenci_onay_kutusu: Kutu | None


def _inline_refs(node: Any, defs: dict[str, Any]) -> Any:
    if isinstance(node, dict):
        if "$ref" in node:
            return _inline_refs(defs[node["$ref"].split("/")[-1]], defs)
        return {k: _inline_refs(v, defs) for k, v in node.items() if k not in ("$defs", "title", "description")}
    if isinstance(node, list):
        return [_inline_refs(v, defs) for v in node]
    return node


def json_schema() -> dict[str, Any]:
    """Structured outputs için düz (ref'siz) JSON şeması."""
    schema = EK1Extraction.model_json_schema()
    return _inline_refs(schema, schema.get("$defs", {}))
