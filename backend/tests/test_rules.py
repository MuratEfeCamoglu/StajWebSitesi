from dataclasses import replace
from datetime import date

import pytest

from app.audit import AuditContext, EK1Fields, Verdict, evaluate_all
from app.audit import calendar
from app.audit.workdays import count_workdays


@pytest.fixture(autouse=True)
def guz_2027(monkeypatch):
    """Güz 2027 takvimi henüz yayımlanmadı; bitiş sınırı kuralı varsayımsal bir tarihle denenir."""
    w = calendar.SummerWindow("2026-27", date(2027, 7, 2), date(2027, 9, 20))
    monkeypatch.setattr(calendar, "_OVERRIDES", {w.egitim_yili: w})


CTX = AuditContext(upload_date=date(2027, 7, 1), current_year=2027)

VALID = EK1Fields(
    ogrenci_no="202313709045",
    ad_soyad="Ayşe Yılmaz",
    tc_kimlik="12345678950",
    ogrenci_eposta="ayse@ornek.com",
    ogrenci_telefon="0532 123 45 67",
    firma_adi="Örnek Yazılım A.Ş.",
    faaliyet_alani="Yazılım geliştirme",
    firma_telefon="0216 234 34 10",
    firma_eposta="info@ornekyazilim.com",
    calisan_sayisi="50",
    muhendis_sayisi="10 Bilgisayar",
    yurt_disi="H",
    baslama_tarihi="02.08.2027",
    bitis_tarihi="27.08.2027",
    cumartesi="H",
    ucret="E",
    staj_gun_sayisi="20",
    yetkili_ad_soyad="Doç. Dr. Hüseyin GÜNEŞ",
    yetkili_unvan="Genel Müdür",
    yetkili_eposta="huseyin@ornekyazilim.com",
    yetkili_telefon="0216 234 34 10",
    ogrenci_onay_tarihi="01.07.2027",
)


def verdicts(fields, ctx=CTX):
    return {r.rule_no: r.verdict for r in evaluate_all(fields, ctx)}


def test_valid_form_all_rules_pass():
    results = evaluate_all(VALID, CTX)
    failed = [(r.rule_no, r.reason) for r in results if r.verdict != Verdict.DOGRU]
    assert failed == []
    assert [r.rule_no for r in results] == [1, 2, 3, 4, 5, 6, 7, 8, 11, 12, 13, 14, 15, 16, 17, 18, 21, 26]


def check(rule_no, expected, **changes):
    got = verdicts(replace(VALID, **changes))[rule_no]
    assert got == expected, f"kural {rule_no}: {got}"


# --- Dokümandaki örnekler ----------------------------------------------------

def test_ornek01_foreign_tc_without_nationality():
    check(3, Verdict.YANLIS, tc_kimlik="99123456740")
    check(3, Verdict.DOGRU, tc_kimlik="99123456740", uyruk="Azerbaycan")


def test_tc_suffix_accepted():
    check(3, Verdict.DOGRU, tc_kimlik="12345678950 / T.C.")


def test_ornek03_16_no_student_phone():
    check(4, Verdict.YANLIS, ogrenci_telefon=None)


def test_student_landline_rejected():
    check(4, Verdict.YANLIS, ogrenci_telefon="0216 234 34 10")


def test_ornek07_firm_name_from_stamp():
    check(5, Verdict.DOGRU, firma_adi="ÖRNEK YAZILIM LTD. ŞTİ.")
    check(5, Verdict.YANLIS, firma_adi="—")


def test_ornek06_short_firm_phone():
    check(7, Verdict.YANLIS, firma_telefon="612 1400")


def test_firm_phone_stamp_exception():
    check(7, Verdict.DOGRU, firma_telefon=None, firma_kase_metni="ÖRNEK A.Ş. Tel: 0216 234 34 10")
    check(7, Verdict.YANLIS, firma_telefon=None, firma_kase_metni="ÖRNEK A.Ş.")


def test_ornek11_firm_email_blank_no_stamp():
    check(8, Verdict.YANLIS, firma_eposta=None)
    check(8, Verdict.DOGRU, firma_eposta=None, firma_kase_metni="ÖRNEK A.Ş. info@ornek.com")


@pytest.mark.parametrize("value", [None, "—"])  # Örnek 13, 14: boş; Örnek 10: "—"
def test_ornek10_13_14_abroad_blank(value):
    check(11, Verdict.YANLIS, yurt_disi=value)


def test_dates_order():
    check(12, Verdict.YANLIS, baslama_tarihi="27.08.2027", bitis_tarihi="02.08.2027")
    check(12, Verdict.YANLIS, bitis_tarihi=None)


def test_ornek06_title_from_name_stamp():
    check(16, Verdict.DOGRU, yetkili_unvan="Daire Başkanı")


def test_ornek06_extension_with_firm_phone():
    check(18, Verdict.DOGRU, yetkili_telefon="10116")
    check(18, Verdict.YANLIS, yetkili_telefon="10116", firma_telefon=None)


def test_ornek16_authority_phone_blank_no_stamp():
    check(18, Verdict.YANLIS, yetkili_telefon=None)


def test_rule21_upload_too_late():
    late = AuditContext(upload_date=date(2027, 7, 20), current_year=2027)
    assert verdicts(VALID, late)[21] == Verdict.YANLIS


def test_rule21_approval_after_upload():
    check(21, Verdict.YANLIS, ogrenci_onay_tarihi="05.07.2027")


# --- Kural 26 ----------------------------------------------------------------

def test_workdays_doc_examples():
    assert count_workdays(date(2027, 8, 2), date(2027, 8, 27)) == 20
    assert count_workdays(date(2027, 7, 19), date(2027, 8, 20)) == 25


def test_workdays_skip_holiday_and_saturday():
    # 15 Temmuz 2027 Perşembe tatil
    assert count_workdays(date(2027, 7, 12), date(2027, 7, 16)) == 4
    assert count_workdays(date(2027, 7, 12), date(2027, 7, 17), saturday=True) == 5


def test_ornek19_25_workdays():
    check(26, Verdict.YANLIS, baslama_tarihi="19.07.2027", bitis_tarihi="20.08.2027")


def test_ornek01_overlaps_fall_semester():
    # 20.09–15.10.2027 = 20 iş günü ama güz (fixture) 20.09.2027'de başlıyor
    check(26, Verdict.YANLIS, baslama_tarihi="20.09.2027", bitis_tarihi="15.10.2027")


def test_starts_before_makeup_exams_end():
    check(26, Verdict.YANLIS, baslama_tarihi="28.06.2027", bitis_tarihi="26.07.2027")


def test_day_count_field_must_be_20():
    check(26, Verdict.YANLIS, staj_gun_sayisi="25")


def test_saturday_counts():
    # Cumartesi dahil 02.08–24.08.2027: 20 iş günü
    check(26, Verdict.DOGRU, cumartesi="E", baslama_tarihi="02.08.2027", bitis_tarihi="24.08.2027")


def test_2027_unknown_fall_calendar(monkeypatch):
    monkeypatch.setattr(calendar, "_OVERRIDES", {})
    ctx = AuditContext(upload_date=date(2027, 6, 1), current_year=2027)
    f = replace(VALID, baslama_tarihi="05.07.2027", bitis_tarihi="02.08.2027", ogrenci_onay_tarihi="01.06.2027")
    assert verdicts(f, ctx)[26] == Verdict.BELIRSIZ
