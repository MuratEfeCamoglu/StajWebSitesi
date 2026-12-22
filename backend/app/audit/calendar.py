"""Akademik takvim ve bayramlar (EK-1 Denetim Kuralları, 'Akademik takvim' bölümü).

Kaynak: Balıkesir Üniversitesi Öğrenci İşleri Daire Başkanlığı akademik takvimi.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, timedelta


@dataclass(frozen=True)
class SummerWindow:
    """Yaz stajı yapılabilecek dönem."""

    egitim_yili: str
    butunleme_bitis: date          # staj bundan SONRA başlar
    guz_baslangic: date | None     # staj bundan ÖNCE biter; None = takvim yayımlanmadı

    @property
    def earliest_start(self) -> date:
        return self.butunleme_bitis + timedelta(days=1)

    @property
    def latest_end(self) -> date | None:
        return self.guz_baslangic - timedelta(days=1) if self.guz_baslangic else None


SUMMER_WINDOWS: list[SummerWindow] = [
    SummerWindow("2022-23", date(2023, 7, 7), date(2023, 10, 2)),
    SummerWindow("2023-24", date(2024, 6, 14), date(2024, 9, 9)),
    SummerWindow("2024-25", date(2025, 6, 20), date(2025, 9, 22)),
    SummerWindow("2025-26", date(2026, 7, 14), date(2026, 9, 14)),
    SummerWindow("2026-27", date(2027, 7, 2), None),
]


_OVERRIDES: dict[str, SummerWindow] = {}


def set_overrides(overrides: dict[str, SummerWindow]) -> None:
    """Komisyonun Ayarlar'dan girdiği dönemler (eğitim yılına göre varsayılanı ezer ya da yenisini ekler)."""
    global _OVERRIDES
    _OVERRIDES = dict(overrides)  # tek atama: okuyan iş parçacıkları yarım liste görmez


def windows() -> list[SummerWindow]:
    merged = {w.egitim_yili: w for w in SUMMER_WINDOWS} | _OVERRIDES
    return sorted(merged.values(), key=lambda w: w.egitim_yili)


def is_overridden(egitim_yili: str) -> bool:
    return egitim_yili in _OVERRIDES


def window_for(start: date) -> SummerWindow | None:
    """Başlama tarihinin yılına ait yaz dönemi."""
    for w in windows():
        if w.butunleme_bitis.year == start.year:
            return w
    return None


# Sabit tarihli resmî bayramlar: (ay, gün)
FIXED_HOLIDAYS = [(1, 1), (4, 23), (5, 1), (5, 19), (7, 15), (8, 30), (10, 29)]
HALF_DAY_HOLIDAYS = [(10, 28)]  # Cumhuriyet Bayramı arifesi, yarım gün

# Dinî bayramlar (yaz dönemine yakın olanlar): (başlangıç, bitiş) dahil
RELIGIOUS_HOLIDAYS: list[tuple[date, date]] = [
    (date(2023, 6, 27), date(2023, 7, 1)),   # Kurban
    (date(2024, 6, 15), date(2024, 6, 19)),  # Kurban
    (date(2025, 6, 5), date(2025, 6, 9)),    # Kurban
    (date(2026, 5, 26), date(2026, 5, 30)),  # Kurban
    (date(2027, 5, 15), date(2027, 5, 19)),  # Kurban
]


def holiday_weight(d: date) -> float:
    """1.0 = tam tatil, 0.5 = yarım gün, 0.0 = tatil değil."""
    if (d.month, d.day) in FIXED_HOLIDAYS:
        return 1.0
    for start, end in RELIGIOUS_HOLIDAYS:
        if start <= d <= end:
            return 1.0
    if (d.month, d.day) in HALF_DAY_HOLIDAYS:
        return 0.5
    return 0.0
