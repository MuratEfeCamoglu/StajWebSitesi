"""EK-1 'Kuralla karar' maddeleri: 1–8, 11–18, 21, 26.

Girdi: formdan okunmuş alanlar (Adım 3'te VLM dolduracak, şimdilik elle).
Çıktı: her madde için DOGRU / YANLIS / BELIRSIZ + gerekçe.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from datetime import date, timedelta
from enum import Enum
from typing import Callable

from . import validators as v
from .calendar import window_for
from .workdays import count_workdays

REQUIRED_WORKDAYS = 20
MIN_DAYS_BEFORE_START = 20


class Verdict(str, Enum):
    DOGRU = "doğru"
    YANLIS = "yanlış"
    BELIRSIZ = "belirsiz"


@dataclass
class RuleResult:
    rule_no: int
    title: str
    verdict: Verdict
    reason: str


@dataclass
class EK1Fields:
    """Formdan okunan ham metinler. Okunamayan / boş alan = None."""

    # Öğrencinin
    ogrenci_no: str | None = None
    ad_soyad: str | None = None
    tc_kimlik: str | None = None
    uyruk: str | None = None
    ogrenci_eposta: str | None = None
    ogrenci_telefon: str | None = None
    # Staj yapılan yerin
    firma_adi: str | None = None
    faaliyet_alani: str | None = None
    firma_telefon: str | None = None
    firma_eposta: str | None = None
    calisan_sayisi: str | None = None
    muhendis_sayisi: str | None = None
    firma_kase_metni: str | None = None  # firma bölümüne basılan kaşedeki metin; kaşe yoksa None
    yurt_disi: str | None = None
    baslama_tarihi: str | None = None
    bitis_tarihi: str | None = None
    cumartesi: str | None = None
    ucret: str | None = None
    staj_gun_sayisi: str | None = None
    # İşveren veya yetkilinin
    yetkili_ad_soyad: str | None = None
    yetkili_unvan: str | None = None
    yetkili_eposta: str | None = None
    yetkili_telefon: str | None = None
    yetkili_kase_metni: str | None = None  # İmza/Kaşe kutusundaki kaşe metni
    # Öğrencinin onayı
    ogrenci_onay_tarihi: str | None = None


@dataclass
class AuditContext:
    upload_date: date
    current_year: int = field(default_factory=lambda: date.today().year)


def _join(problems: list[str]) -> str:
    text = "; ".join(problems)
    return text[:1].upper() + text[1:] + "."


RuleFn = Callable[[EK1Fields, AuditContext], tuple[bool | None, str]]
_RULES: list[tuple[int, str, RuleFn]] = []


def rule(no: int, title: str):
    def deco(fn: RuleFn) -> RuleFn:
        _RULES.append((no, title, fn))
        return fn
    return deco


def _stamps(f: EK1Fields) -> str:
    return " ".join(s for s in (f.firma_kase_metni, f.yetkili_kase_metni) if s)


# --- Öğrencinin --------------------------------------------------------------

@rule(1, "Öğrenci numarası doğru biçimde girilmiş mi?")
def r01(f, ctx):
    if v.is_blank(f.ogrenci_no):
        return False, "Öğrenci numarası boş."
    if v.is_valid_student_no(f.ogrenci_no, ctx.current_year):
        return True, "12 hane, YYYY13709NNN düzeninde, giriş yılı geçerli."
    return False, f"'{f.ogrenci_no}' YYYY13709NNN düzenine uymuyor ya da giriş yılı 2015–{ctx.current_year} dışında."


@rule(2, "Ad ve soyad yalnızca harflerden mi oluşuyor?")
def r02(f, ctx):
    if v.is_valid_person_name(f.ad_soyad):
        return True, "Ad ve soyad geçerli."
    return False, f"Ad soyad geçersiz: '{f.ad_soyad or ''}' (en az iki sözcük, her biri en az iki harf, yalnız harf)."


@rule(3, "TC kimlik numarası geçerli mi?")
def r03(f, ctx):
    tc = v.extract_tc(f.tc_kimlik)
    if not tc:
        return False, "TC kimlik numarası boş."
    if not v.tc_checksum_ok(tc):
        return False, f"'{tc}' TC kimlik numarası doğrulama algoritmasına uymuyor."
    if tc.startswith("99") and v.is_blank(f.uyruk):
        return False, "Numara 99 ile başlıyor (yabancı kimlik), uyruk yazılmamış."
    return True, "TC kimlik numarası geçerli."


@rule(4, "Öğrencinin e-posta adresi ve telefonu girilmiş mi, biçimleri doğru mu?")
def r04(f, ctx):
    problems = []
    if v.is_blank(f.ogrenci_eposta):
        problems.append("e-posta yazılmamış")
    elif not v.is_valid_email(f.ogrenci_eposta):
        problems.append(f"e-posta biçimi hatalı ('{f.ogrenci_eposta}')")
    if v.is_blank(f.ogrenci_telefon):
        problems.append("telefon yazılmamış")
    elif not v.is_mobile_phone(f.ogrenci_telefon):
        problems.append(f"telefon cep telefonu biçiminde değil ('{f.ogrenci_telefon}')")
    if problems:
        return False, _join(problems)
    return True, "E-posta ve cep telefonu geçerli."


# --- Staj yapılan yerin ------------------------------------------------------

@rule(5, "Firma adı girilmiş mi?")
def r05(f, ctx):
    if not v.is_blank(f.firma_adi):
        return True, "Firma adı yazılmış."
    return False, "Firma adı boş."


@rule(6, "Faaliyet alanı girilmiş mi?")
def r06(f, ctx):
    if not v.is_blank(f.faaliyet_alani):
        return True, "Faaliyet alanı yazılmış."
    return False, "Faaliyet alanı boş."


@rule(7, "Firma telefon numarası girilmiş mi, uygun bir numara mı?")
def r07(f, ctx):
    if v.is_blank(f.firma_telefon):
        if v.text_contains_phone(f.firma_kase_metni):
            return True, "Alan boş ama firma kaşesinde telefon var (kaşe istisnası)."
        return False, "Firma telefonu boş, kaşede de telefon yok."
    if v.any_valid_phone(f.firma_telefon):
        return True, "Firma telefonu geçerli."
    return False, f"'{f.firma_telefon}' geçerli bir telefon değil (kısa/dahili numara kabul edilmez)."


@rule(8, "Firma e-posta adresi girilmiş mi, uygun biçimde mi?")
def r08(f, ctx):
    if v.is_blank(f.firma_eposta):
        if v.text_contains_email(f.firma_kase_metni):
            return True, "Alan boş ama firma kaşesinde e-posta var (kaşe istisnası)."
        return False, "Firma e-postası boş, kaşe de yok / kaşede e-posta yok."
    if v.is_valid_email(f.firma_eposta):
        return True, "Firma e-postası geçerli."
    return False, f"'{f.firma_eposta}' e-posta biçimine uymuyor."


def _yes_no_rule(value: str | None, label: str) -> tuple[bool, str]:
    if v.parse_yes_no(value) is not None:
        return True, f"{label} alanı geçerli ('{value.strip()}')."
    if v.is_blank(value):
        return False, f"{label} alanı boş."
    return False, f"{label} alanı E/H/Evet/Hayır değil ('{value}')."


@rule(11, "Yurt dışı stajı bilgisi doğru biçimde girilmiş mi?")
def r11(f, ctx):
    return _yes_no_rule(f.yurt_disi, "Yurt dışı")


@rule(12, "Staj başlama ve bitiş tarihleri doğru girilmiş mi?")
def r12(f, ctx):
    s, e = v.parse_date(f.baslama_tarihi), v.parse_date(f.bitis_tarihi)
    if s is None:
        return False, f"Başlama tarihi yok ya da geçersiz ('{f.baslama_tarihi or ''}')."
    if e is None:
        return False, f"Bitiş tarihi yok ya da geçersiz ('{f.bitis_tarihi or ''}')."
    if s >= e:
        return False, "Başlama tarihi bitiş tarihinden önce değil."
    return True, "Tarihler geçerli, başlama bitişten önce."


@rule(13, "Cumartesi çalışma bilgisi doğru biçimde girilmiş mi?")
def r13(f, ctx):
    return _yes_no_rule(f.cumartesi, "Cumartesi")


@rule(14, "Ücret bilgisi doğru biçimde girilmiş mi?")
def r14(f, ctx):
    return _yes_no_rule(f.ucret, "Ücret")


# --- İşveren veya yetkilinin -------------------------------------------------

@rule(15, "Yetkilinin adı soyadı girilmiş mi, yalnızca harflerden mi oluşuyor?")
def r15(f, ctx):
    if v.is_valid_person_name(f.yetkili_ad_soyad, allow_titles=True):
        return True, "Yetkili adı soyadı geçerli."
    return False, f"Yetkili adı soyadı geçersiz: '{f.yetkili_ad_soyad or ''}'."


@rule(16, "Yetkilinin görev unvanı girilmiş mi?")
def r16(f, ctx):
    if not v.is_blank(f.yetkili_unvan):
        return True, "Görev unvanı yazılmış."
    return False, "Görev unvanı boş."


@rule(17, "Yetkilinin e-posta adresi girilmiş mi, doğru biçimde mi?")
def r17(f, ctx):
    if v.is_blank(f.yetkili_eposta):
        if v.text_contains_email(f.yetkili_kase_metni):
            return True, "Alan boş ama yetkili bölümündeki kaşede e-posta var."
        return False, "Yetkili e-postası boş, kaşede de e-posta yok."
    if v.is_valid_email(f.yetkili_eposta):
        return True, "Yetkili e-postası geçerli."
    return False, f"'{f.yetkili_eposta}' e-posta biçimine uymuyor."


_EXTENSION = re.compile(r"^\d{2,6}$")


@rule(18, "Yetkilinin telefon numarası girilmiş mi, doğru biçimde mi?")
def r18(f, ctx):
    if v.is_blank(f.yetkili_telefon):
        if v.text_contains_phone(_stamps(f)):
            return True, "Alan boş ama kaşede telefon var (kaşe istisnası)."
        return False, "Yetkili telefonu boş, kaşede de numara yok."
    if v.any_valid_phone(f.yetkili_telefon):
        return True, "Yetkili telefonu geçerli."
    firm_phone_known = v.any_valid_phone(f.firma_telefon) or v.text_contains_phone(_stamps(f))
    if _EXTENSION.match(re.sub(r"\s", "", f.yetkili_telefon)) and firm_phone_known:
        return True, "Dahili numara; firma telefonu formda/kaşede yazılı."
    return False, f"'{f.yetkili_telefon}' geçerli bir telefon değil."


# --- Öğrencinin onayı --------------------------------------------------------

@rule(21, "Onay tarihi doğru mu, belge zamanında teslim edilmiş mi?")
def r21(f, ctx):
    onay = v.parse_date(f.ogrenci_onay_tarihi)
    if onay is None:
        return False, f"Öğrenci onay tarihi yok ya da geçersiz ('{f.ogrenci_onay_tarihi or ''}')."
    if onay > ctx.upload_date:
        return False, f"Onay tarihi ({onay:%d.%m.%Y}) yükleme tarihinden ({ctx.upload_date:%d.%m.%Y}) sonra."
    start = v.parse_date(f.baslama_tarihi)
    if start is None:
        return False, "Başlama tarihi okunamadığı için teslim süresi denetlenemedi."
    deadline = start - timedelta(days=MIN_DAYS_BEFORE_START)
    if ctx.upload_date > deadline:
        return False, (
            f"Belge {ctx.upload_date:%d.%m.%Y} tarihinde yüklenmiş; staj başlangıcından en az "
            f"{MIN_DAYS_BEFORE_START} gün önce ({deadline:%d.%m.%Y} ve öncesi) yüklenmeliydi."
        )
    return True, "Onay tarihi geçerli, belge zamanında yüklenmiş."


# --- Form ve tarihler --------------------------------------------------------

_DAY_COUNT = re.compile(r"\d+")


@rule(26, "Staj tarihleri staj yapmaya uygun mu?")
def r26(f, ctx):
    problems: list[str] = []
    m = _DAY_COUNT.search(f.staj_gun_sayisi or "")
    if not m or int(m.group()) != REQUIRED_WORKDAYS:
        problems.append(f"'Gün sayısı' alanında {REQUIRED_WORKDAYS} yazmıyor ('{f.staj_gun_sayisi or ''}')")

    s, e = v.parse_date(f.baslama_tarihi), v.parse_date(f.bitis_tarihi)
    if s is None or e is None or s >= e:
        problems.append("başlama/bitiş tarihleri geçersiz")
        return False, _join(problems)

    saturday = v.parse_yes_no(f.cumartesi) is True
    days = count_workdays(s, e, saturday)
    if days != REQUIRED_WORKDAYS:
        days_txt = f"{days:g}".replace(".", ",")
        problems.append(f"{s:%d.%m}–{e:%d.%m.%Y} arası {days_txt} iş günü, {REQUIRED_WORKDAYS} olmalı")

    w = window_for(s)
    if w is None:
        return None, "Bu yıl için akademik takvim tanımlı değil."
    if s < w.earliest_start:
        problems.append(f"staj bahar bütünleme sınavları bitmeden başlıyor (en erken {w.earliest_start:%d.%m.%Y})")
    if w.latest_end is None:
        if problems:
            return False, _join(problems)
        return None, f"{w.egitim_yili} sonrası güz yarıyılı takvimi yayımlanmadı; bitiş sınırı denetlenemedi."
    if e > w.latest_end:
        problems.append(f"staj {w.guz_baslangic:%d.%m.%Y}'de başlayan güz yarıyılına taşıyor")

    if problems:
        return False, _join(problems)
    return True, f"{REQUIRED_WORKDAYS} iş günü, yaz stajı dönemi içinde."


# --- Toplu çalıştırma --------------------------------------------------------

def evaluate_all(fields: EK1Fields, ctx: AuditContext) -> list[RuleResult]:
    results = []
    for no, title, fn in sorted(_RULES, key=lambda r: r[0]):
        ok, reason = fn(fields, ctx)
        verdict = Verdict.BELIRSIZ if ok is None else (Verdict.DOGRU if ok else Verdict.YANLIS)
        results.append(RuleResult(no, title, verdict, reason))
    return results


CODE_RULE_NUMBERS = sorted(no for no, _, _ in _RULES)
