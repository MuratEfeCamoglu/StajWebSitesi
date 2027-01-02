"""EK-1 Denetim Kuralları — "Ortak tanımlar" bölümündeki doğrulayıcılar."""

from __future__ import annotations

import re
from datetime import date

BLANK_TOKENS = {"", "-", "—", "–", "yok"}


def tr_lower(s: str) -> str:
    return s.replace("I", "ı").replace("İ", "i").lower()


# --- Boş sayılan değer -------------------------------------------------------

def is_blank(value: str | None) -> bool:
    """Hiçbir şey yazılmamışsa ya da yalnızca -, — veya 'yok' yazılmışsa boştur."""
    if value is None:
        return True
    return tr_lower(value.strip()) in BLANK_TOKENS


# --- E/H alanı ---------------------------------------------------------------

YES = {"e", "evet"}
NO = {"h", "hayır", "hayir"}


def parse_yes_no(value: str | None) -> bool | None:
    """E/Evet → True, H/Hayır → False, diğer her şey (boş dahil) → None (yanlış)."""
    if value is None:
        return None
    v = tr_lower(value.strip())
    if v in YES:
        return True
    if v in NO:
        return False
    return None


# --- Tarih biçimi ------------------------------------------------------------

MONTHS = {
    "ocak": 1, "şubat": 2, "mart": 3, "nisan": 4, "mayıs": 5, "haziran": 6,
    "temmuz": 7, "ağustos": 8, "eylül": 9, "ekim": 10, "kasım": 11, "aralık": 12,
}

_NUMERIC_DATE = re.compile(r"^(\d{1,2})([./-])(\d{1,2})\2(\d{4})$")
_TEXT_DATE = re.compile(r"^(\d{1,2})\s+([^\d\s]+)\s+(\d{4})$")


def parse_date(value: str | None) -> date | None:
    """Gün-ay-yıl sırası; ayraç . / -; ay yazıyla olabilir. Takvimde var olmalı."""
    if is_blank(value):
        return None
    v = value.strip()
    m = _NUMERIC_DATE.match(v)
    if m:
        d, mo, y = int(m.group(1)), int(m.group(3)), int(m.group(4))
    else:
        m = _TEXT_DATE.match(v)
        if not m:
            return None
        mo = MONTHS.get(tr_lower(m.group(2)))
        if mo is None:
            return None
        d, y = int(m.group(1)), int(m.group(3))
    try:
        return date(y, mo, d)
    except ValueError:
        return None


# --- E-posta biçimi ----------------------------------------------------------

_EMAIL_IN_TEXT = re.compile(r"[^\s@]+@[^\s@]+\.[^\s@]+")


def is_valid_email(value: str | None) -> bool:
    if is_blank(value):
        return False
    v = value.strip()
    if " " in v or v.count("@") != 1:
        return False
    local, domain = v.split("@")
    if not local or "." not in domain:
        return False
    return all(part for part in domain.split("."))


def text_contains_email(text: str | None) -> bool:
    if not text:
        return False
    return any(is_valid_email(c) for c in _EMAIL_IN_TEXT.findall(text))


# --- Telefon biçimi ----------------------------------------------------------

def normalize_phone(value: str) -> str:
    """Boşluk, tire, parantez, nokta atılır; baştaki +90, 90 ya da 0 atılır."""
    v = re.sub(r"[\s\-().]", "", value.strip())
    if v.startswith("+90"):
        v = v[3:]
    elif v.startswith("90") and len(v) == 12:
        v = v[2:]
    if v.startswith("0"):
        v = v[1:]
    return v


def is_valid_phone(value: str | None) -> bool:
    """10 hane: sabit 2/3/4, cep 5, ya da 850 ile başlar. Ya da 444 ile başlayan 7 hane."""
    if is_blank(value):
        return False
    v = normalize_phone(value)
    if not v.isdigit():
        return False
    if len(v) == 10:
        return v[0] in "2345" or v.startswith("850")
    return len(v) == 7 and v.startswith("444")


def is_mobile_phone(value: str | None) -> bool:
    if is_blank(value):
        return False
    v = normalize_phone(value)
    return v.isdigit() and len(v) == 10 and v[0] == "5"


_PHONE_SPLIT = re.compile(r"[,;/\n]|\bveya\b|\bya da\b", re.IGNORECASE)
_PHONE_IN_TEXT = re.compile(r"\+?[\d][\d\s\-().]{5,}\d")


def split_phones(value: str) -> list[str]:
    return [p.strip() for p in _PHONE_SPLIT.split(value) if p.strip()]


def any_valid_phone(value: str | None) -> bool:
    """Alana birden fazla numara yazılmışsa en az biri biçime uymalı."""
    if is_blank(value):
        return False
    return any(is_valid_phone(p) for p in split_phones(value))


def text_contains_phone(text: str | None) -> bool:
    if not text:
        return False
    return any(is_valid_phone(c) for c in _PHONE_IN_TEXT.findall(text))


# --- TC kimlik numarası ------------------------------------------------------

def extract_tc(value: str | None) -> str | None:
    """'12345678950 / T.C.' gibi eklerden önceki rakam kısmını alır."""
    if is_blank(value):
        return None
    m = re.match(r"\s*([\d ]+)", value)
    if not m:
        return None
    return m.group(1).replace(" ", "")


def tc_checksum_ok(tc: str) -> bool:
    if len(tc) != 11 or not tc.isdigit() or tc[0] == "0":
        return False
    d = [int(c) for c in tc]
    tenth = ((d[0] + d[2] + d[4] + d[6] + d[8]) * 7 - (d[1] + d[3] + d[5] + d[7])) % 10
    if tenth != d[9]:
        return False
    return sum(d[:10]) % 10 == d[10]


# --- Öğrenci numarası --------------------------------------------------------

_STUDENT_NO = re.compile(r"^(\d{4})137090(\d{2})$")  # giriş yılı + bölüm kodu + 0XY
FIRST_INTAKE_YEAR = 2015


def is_valid_student_no(value: str | None, current_year: int) -> bool:
    if is_blank(value):
        return False
    m = _STUDENT_NO.match(value.strip())
    if not m:
        return False
    return FIRST_INTAKE_YEAR <= int(m.group(1)) <= current_year


# --- Ad soyad ----------------------------------------------------------------

_LETTERS = re.compile(r"^[A-Za-zÇĞİÖŞÜçğıöşüÂÎÛâîû]+$")
_INITIAL = re.compile(r"^[A-Za-zÇĞİÖŞÜçğıöşü]\.$")
TITLES = {
    "prof.", "doç.", "dr.", "öğr.", "gör.", "üyesi", "arş.", "uzm.", "müh.",
    "av.", "yrd.", "ins.", "mak.", "elk.",
}


def is_valid_person_name(value: str | None, allow_titles: bool = False) -> bool:
    """Yalnız harf + boşluk; en az iki sözcük; her sözcük en az iki harf.

    allow_titles=True (kural 15): baştaki unvanlar ve noktalı tek harf kısaltmaları kabul.
    """
    if is_blank(value):
        return False
    tokens = value.split()
    if allow_titles:
        while tokens and tr_lower(tokens[0]) in TITLES:
            tokens = tokens[1:]
    if len(tokens) < 2:
        return False
    for t in tokens:
        if allow_titles and _INITIAL.match(t):
            continue
        if not _LETTERS.match(t) or len(t) < 2:
            return False
    # En az bir tam sözcük (soyad) olmalı
    return any(_LETTERS.match(t) for t in tokens)
