from datetime import date

import pytest

from app.audit import validators as v


@pytest.mark.parametrize("value", [None, "", "  ", "-", "—", "yok", "YOK"])
def test_blank(value):
    assert v.is_blank(value)


@pytest.mark.parametrize("value,expected", [
    ("E", True), ("Evet", True), ("H", False), ("Hayır", False), ("HAYIR", False),
    ("", None), ("—", None), ("belki", None), (None, None),
])
def test_yes_no(value, expected):
    assert v.parse_yes_no(value) is expected


@pytest.mark.parametrize("value,expected", [
    ("03.08.2026", date(2026, 8, 3)),
    ("03/08/2026", date(2026, 8, 3)),
    ("03-08-2026", date(2026, 8, 3)),
    ("3 Ağustos 2026", date(2026, 8, 3)),
    ("3 AĞUSTOS 2026", date(2026, 8, 3)),
    ("31.02.2026", None),        # takvimde yok
    ("2026-08-03", None),        # sıra yanlış
    ("03.08/2026", None),        # karışık ayraç
    ("", None),
])
def test_parse_date(value, expected):
    assert v.parse_date(value) == expected


@pytest.mark.parametrize("value,ok", [
    ("ali@gmail.com", True),
    ("ali.veli@firma.com.tr", True),
    ("@gmail.com", False),
    ("ali@gmail", False),
    ("ali@@gmail.com", False),
    ("ali @gmail.com", False),
    ("", False),
])
def test_email(value, ok):
    assert v.is_valid_email(value) is ok


@pytest.mark.parametrize("value,ok", [
    ("0850 222 07 24", True),
    ("+90 216 234 3410", True),
    ("444 1 234", True),
    ("(0532) 123-45-67", True),
    ("905321234567", True),
    ("612 1400", False),         # Örnek 06: kısa numara
    ("10116", False),            # dahili
    ("0632 123 45 67", False),   # 6 ile başlıyor
])
def test_phone(value, ok):
    assert v.is_valid_phone(value) is ok


def test_mobile_only():
    assert v.is_mobile_phone("0532 123 45 67")
    assert not v.is_mobile_phone("0216 234 34 10")


def test_multiple_phones_one_valid():
    assert v.any_valid_phone("612 1400 / 0216 234 34 10")


@pytest.mark.parametrize("value,ok", [
    ("10000000146", True),
    ("12345678950", True),
    ("12345678951", False),      # 11. hane yanlış
    ("02345678950", False),      # 0 ile başlıyor
    ("1234567895", False),       # 10 hane
])
def test_tc_checksum(value, ok):
    assert v.tc_checksum_ok(value) is ok


def test_extract_tc_with_suffix():
    assert v.extract_tc("12345678950 / T.C.") == "12345678950"


@pytest.mark.parametrize("value,ok", [
    ("202313709045", True),
    ("201213709045", False),     # 2015'ten önce
    ("202313709145", False),     # son üç hane 0 ile başlamalı
    ("20231370904", False),      # 11 hane
    ("202714709045", False),     # bölüm kodu yanlış
    ("203013709045", False),     # gelecek yıl
])
def test_student_no(value, ok):
    assert v.is_valid_student_no(value, current_year=2026) is ok


@pytest.mark.parametrize("value,titles,ok", [
    ("Ayşe Yılmaz", False, True),
    ("Ayşe Nur Çelik", False, True),
    ("Ayşe", False, False),
    ("A Yılmaz", False, False),
    ("Ayşe Yılmaz2", False, False),
    ("Doç. Dr. Deniz ÖRNEK", True, True),
    ("H. Alper Yılmaz", True, True),
    ("Doç. Dr. Deniz ÖRNEK", False, False),
])
def test_person_name(value, titles, ok):
    assert v.is_valid_person_name(value, allow_titles=titles) is ok
