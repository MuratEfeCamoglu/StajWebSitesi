from datetime import date

from app import config


def test_audit_date_uses_upload_date_by_default(monkeypatch):
    monkeypatch.delenv("STAJ_DEMO_TODAY", raising=False)
    assert config.audit_date(date(2026, 12, 21)) == date(2026, 12, 21)


def test_audit_date_demo_override(monkeypatch):
    monkeypatch.setenv("STAJ_DEMO_TODAY", "2027-07-01")
    assert config.audit_date(date(2026, 12, 21)) == date(2027, 7, 1)
