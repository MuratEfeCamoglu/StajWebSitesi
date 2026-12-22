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


# Sabit tarihli resmî tatiller (2429 sayılı Kanun): (ay, gün) → (ad, tür)
FIXED_HOLIDAYS: dict[tuple[int, int], tuple[str, str]] = {
    (1, 1): ("Yılbaşı", "resmî"),
    (4, 23): ("Ulusal Egemenlik ve Çocuk Bayramı", "millî"),
    (5, 1): ("Emek ve Dayanışma Günü", "resmî"),
    (5, 19): ("Atatürk'ü Anma, Gençlik ve Spor Bayramı", "millî"),
    (7, 15): ("Demokrasi ve Millî Birlik Günü", "resmî"),
    (8, 30): ("Zafer Bayramı", "millî"),
    (10, 29): ("Cumhuriyet Bayramı", "millî"),
}
HALF_DAY_HOLIDAYS = {(10, 28): "Cumhuriyet Bayramı arifesi"}  # öğleden sonra tatil

# Dinî bayramlar: (ad, ilk gün, son gün) dahil; ilk günden önceki gün arifedir (yarım gün).
# 2027'ye kadar Diyanet takvimi; sonrası hesapla bulunan tarihler, resmî takvim yayımlanınca kontrol edilmeli.
RELIGIOUS_CONFIRMED_UNTIL = 2027
RELIGIOUS_HOLIDAYS: list[tuple[str, date, date]] = [
    ("Ramazan Bayramı", date(2023, 4, 21), date(2023, 4, 23)),
    ("Kurban Bayramı", date(2023, 6, 28), date(2023, 7, 1)),
    ("Ramazan Bayramı", date(2024, 4, 10), date(2024, 4, 12)),
    ("Kurban Bayramı", date(2024, 6, 16), date(2024, 6, 19)),
    ("Ramazan Bayramı", date(2025, 3, 30), date(2025, 4, 1)),
    ("Kurban Bayramı", date(2025, 6, 6), date(2025, 6, 9)),
    ("Ramazan Bayramı", date(2026, 3, 20), date(2026, 3, 22)),
    ("Kurban Bayramı", date(2026, 5, 27), date(2026, 5, 30)),
    ("Ramazan Bayramı", date(2027, 3, 9), date(2027, 3, 11)),
    ("Kurban Bayramı", date(2027, 5, 16), date(2027, 5, 19)),
    ("Ramazan Bayramı", date(2028, 2, 26), date(2028, 2, 28)),
    ("Kurban Bayramı", date(2028, 5, 5), date(2028, 5, 8)),
    ("Ramazan Bayramı", date(2029, 2, 14), date(2029, 2, 16)),
    ("Kurban Bayramı", date(2029, 4, 24), date(2029, 4, 27)),
    ("Ramazan Bayramı", date(2030, 2, 4), date(2030, 2, 6)),
    ("Kurban Bayramı", date(2030, 4, 13), date(2030, 4, 16)),
]
LAST_HOLIDAY_YEAR = max(end.year for _, _, end in RELIGIOUS_HOLIDAYS)


def holiday_weight(d: date) -> float:
    """1.0 = tam tatil, 0.5 = yarım gün (arife), 0.0 = tatil değil."""
    if (d.month, d.day) in FIXED_HOLIDAYS or any(a <= d <= b for _, a, b in RELIGIOUS_HOLIDAYS):
        return 1.0
    if (d.month, d.day) in HALF_DAY_HOLIDAYS or any(d == a - timedelta(days=1) for _, a, _ in RELIGIOUS_HOLIDAYS):
        return 0.5
    return 0.0


@dataclass(frozen=True)
class Holiday:
    ad: str
    baslangic: date
    bitis: date
    tur: str                # resmî | millî | dinî
    yarim_gun: bool = False
    kesin: bool = True      # False: Diyanet takvimi henüz yayımlanmadı


def upcoming_holidays(today: date) -> list[Holiday]:
    """Bugünden (dahil) listenin son yılına kadar, tarih sırasıyla bütün tatiller."""
    out = []
    for year in range(today.year, LAST_HOLIDAY_YEAR + 1):
        out += [Holiday(ad, d := date(year, m, g), d, tur) for (m, g), (ad, tur) in FIXED_HOLIDAYS.items()]
        out += [Holiday(ad, d := date(year, m, g), d, "millî", True) for (m, g), ad in HALF_DAY_HOLIDAYS.items()]
    for ad, a, b in RELIGIOUS_HOLIDAYS:
        kesin = a.year <= RELIGIOUS_CONFIRMED_UNTIL
        arife = a - timedelta(days=1)
        out += [Holiday(f"{ad} arifesi", arife, arife, "dinî", True, kesin), Holiday(ad, a, b, "dinî", False, kesin)]
    return sorted((h for h in out if h.bitis >= today), key=lambda h: (h.baslangic, h.bitis))


AYLAR = ["Ocak", "Şubat", "Mart", "Nisan", "Mayıs", "Haziran",
         "Temmuz", "Ağustos", "Eylül", "Ekim", "Kasım", "Aralık"]


def gun_ay(a: date, b: date | None = None) -> str:
    """"23 Nisan", "9–11 Mart", "30 Mart – 1 Nisan"."""
    if b is None or a == b:
        return f"{a.day} {AYLAR[a.month - 1]}"
    if a.month == b.month:
        return f"{a.day}–{b.day} {AYLAR[a.month - 1]}"
    return f"{gun_ay(a)} – {gun_ay(b)}"
