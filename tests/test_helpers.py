"""Pure helper / parsing regression tests (no HTTP)."""

from datetime import date, timedelta

import app as app_module


def test_is_valid_email():
    assert app_module.is_valid_email("a@b.co") is True
    assert app_module.is_valid_email("") is False
    assert app_module.is_valid_email("nope") is False
    assert app_module.is_valid_email("a@b") is False


def test_parse_expiry_info_active_and_expired():
    today = date.today()
    status, dt = app_module.parse_expiry_info((today + timedelta(days=40)).isoformat())
    assert status == "active"
    assert dt is not None

    status, dt = app_module.parse_expiry_info((today - timedelta(days=3)).isoformat())
    assert status == "expired"

    status, dt = app_module.parse_expiry_info((today + timedelta(days=5)).isoformat())
    assert status == "expiring_month"


def test_parse_date_string_na():
    assert app_module.parse_date_string("N/A") is None
    assert app_module.parse_date_string("") is None


def test_add_months_clamps_end_of_month():
    d = date(2024, 1, 31)
    assert app_module.add_months(d, 1) == date(2024, 2, 29)
