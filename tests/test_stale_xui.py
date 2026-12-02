"""Expired XUI (stale accounts) API regression tests with mocked XUI client."""

from datetime import datetime, timedelta

import app as app_module


class FakeXUIClient:
    def __init__(self, phpsessid=None):
        self.phpsessid = phpsessid

    def verify_session(self):
        return True

    def get_credits(self):
        return 0

    def get_lines_expired_longer_than(self, days=90, include_disabled=True):
        cutoff = datetime.now() - timedelta(days=days)
        return [
            {
                "line_id": "101",
                "username": "staleuser1",
                "owner": "reseller",
                "status": "Expired",
                "is_disabled": False,
                "max_connections": "1",
                "exp_date": (cutoff - timedelta(days=10)).strftime("%Y-%m-%d"),
                "days_expired": days + 10,
                "months_expired": max(1, (days + 10) // 30),
            },
            {
                "line_id": "102",
                "username": "staleuser2",
                "owner": "reseller",
                "status": "Expired",
                "is_disabled": False,
                "max_connections": "2",
                "exp_date": (cutoff - timedelta(days=40)).strftime("%Y-%m-%d"),
                "days_expired": days + 40,
                "months_expired": max(1, (days + 40) // 30),
            },
            {
                "line_id": "103",
                "username": "orphan_xui",
                "owner": "reseller",
                "status": "Expired",
                "is_disabled": True,
                "max_connections": "1",
                "exp_date": (cutoff - timedelta(days=5)).strftime("%Y-%m-%d"),
                "days_expired": days + 5,
                "months_expired": max(1, (days + 5) // 30),
            },
        ]


def test_stale_accounts_maps_local_subscribers(admin_client, monkeypatch):
    monkeypatch.setattr(app_module, "XUIClient", FakeXUIClient)

    resp = admin_client.get("/xui/stale-accounts?months=3")
    assert resp.status_code == 200
    data = resp.get_json()
    assert data["count"] == 3
    assert data["notice_days"] == 14

    by_user = {a["username"]: a for a in data["accounts"]}
    assert by_user["staleuser1"]["local_count"] == 1
    assert by_user["staleuser1"]["email_count"] == 0  # no email on Cara
    assert by_user["staleuser2"]["email_count"] == 1
    assert by_user["orphan_xui"]["local_count"] == 0


def test_stale_mark_notified_persists(admin_client, store):
    import json

    resp = admin_client.post(
        "/xui/stale-accounts/notify",
        json={"usernames": ["staleuser1", "orphan_xui"], "notice_days": 14},
    )
    assert resp.status_code == 200
    payload = resp.get_json()
    assert payload["ok"] is True
    assert payload["count"] == 2

    notice_map = json.loads(store.settings["stale_xui_notices"])
    assert "staleuser1" in notice_map
    assert notice_map["staleuser1"]["delete_after"] == payload["delete_after"]


def test_stale_accounts_requires_admin(staff_client, monkeypatch):
    monkeypatch.setattr(app_module, "XUIClient", FakeXUIClient)
    resp = staff_client.get("/xui/stale-accounts")
    assert resp.status_code == 403
