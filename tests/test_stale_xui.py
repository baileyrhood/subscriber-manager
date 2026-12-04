"""Expired XUI (stale accounts) API regression tests with mocked XUI client."""

from datetime import datetime, timedelta

import app as app_module


class FakeXUIClient:
    disabled = []
    deleted = []

    def __init__(self, phpsessid=None):
        self.phpsessid = phpsessid

    def verify_session(self):
        return True

    def get_credits(self):
        return 0

    def disable_line(self, username=None, line_id=None):
        if username == "badline":
            raise RuntimeError("XUI disable rejected")
        FakeXUIClient.disabled.append(username)
        return {"ok": True, "action": "disable", "username": username, "line_id": line_id or "1"}

    def delete_line(self, username=None, line_id=None):
        if username == "badline":
            raise RuntimeError("XUI delete rejected")
        FakeXUIClient.deleted.append(username)
        return {"ok": True, "action": "delete", "username": username, "line_id": line_id or "1"}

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


def test_stale_line_disable_success(admin_client, monkeypatch):
    FakeXUIClient.disabled = []
    FakeXUIClient.deleted = []
    monkeypatch.setattr(app_module, "get_verified_xui_client", lambda conn: FakeXUIClient("sid"))

    resp = admin_client.post(
        "/xui/stale-accounts/action",
        json={"action": "disable", "usernames": ["staleuser1", "orphan_xui"]},
    )
    assert resp.status_code == 200
    data = resp.get_json()
    assert data["ok"] is True
    assert data["action"] == "disable"
    assert data["success_count"] == 2
    assert data["fail_count"] == 0
    assert FakeXUIClient.disabled == ["staleuser1", "orphan_xui"]
    assert FakeXUIClient.deleted == []


def test_stale_line_delete_clears_notices(admin_client, store, monkeypatch):
    import json

    FakeXUIClient.disabled = []
    FakeXUIClient.deleted = []
    monkeypatch.setattr(app_module, "get_verified_xui_client", lambda conn: FakeXUIClient("sid"))

    store.settings["stale_xui_notices"] = json.dumps({
        "staleuser1": {"notified_at": "2026-01-01", "delete_after": "2026-01-15"},
        "keepme": {"notified_at": "2026-01-01", "delete_after": "2026-01-15"},
    })

    resp = admin_client.post(
        "/xui/stale-accounts/action",
        json={"action": "delete", "usernames": ["staleuser1"]},
    )
    assert resp.status_code == 200
    data = resp.get_json()
    assert data["success_count"] == 1
    assert FakeXUIClient.deleted == ["staleuser1"]

    notice_map = json.loads(store.settings["stale_xui_notices"])
    assert "staleuser1" not in notice_map
    assert "keepme" in notice_map


def test_stale_line_action_partial_failure(admin_client, monkeypatch):
    FakeXUIClient.disabled = []
    FakeXUIClient.deleted = []
    monkeypatch.setattr(app_module, "get_verified_xui_client", lambda conn: FakeXUIClient("sid"))

    resp = admin_client.post(
        "/xui/stale-accounts/action",
        json={"action": "disable", "usernames": ["staleuser1", "badline"]},
    )
    assert resp.status_code == 200
    data = resp.get_json()
    assert data["success_count"] == 1
    assert data["fail_count"] == 1
    assert data["succeeded"] == ["staleuser1"]
    assert data["failed"][0]["username"] == "badline"


def test_stale_line_action_requires_admin(staff_client, monkeypatch):
    monkeypatch.setattr(app_module, "get_verified_xui_client", lambda conn: FakeXUIClient("sid"))
    resp = staff_client.post(
        "/xui/stale-accounts/action",
        json={"action": "disable", "usernames": ["staleuser1"]},
    )
    assert resp.status_code == 403


def test_stale_line_action_rejects_bad_action(admin_client, monkeypatch):
    monkeypatch.setattr(app_module, "get_verified_xui_client", lambda conn: FakeXUIClient("sid"))
    resp = admin_client.post(
        "/xui/stale-accounts/action",
        json={"action": "purge", "usernames": ["staleuser1"]},
    )
    assert resp.status_code == 400
