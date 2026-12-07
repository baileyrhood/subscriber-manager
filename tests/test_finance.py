"""Regression tests for Monthly Revenue vs Credit Spend summary & ledger."""

from __future__ import annotations

from datetime import date, timedelta

import app as app_module


def test_staff_blocked_from_finance_endpoints_and_ui(staff_client):
    assert staff_client.get("/finance/summary").status_code == 403
    assert staff_client.post("/finance/entry", json={"entry_type": "revenue", "amount": 15}).status_code == 403
    assert staff_client.post("/finance/entry/1/delete").status_code == 403
    assert staff_client.post("/finance/settings", json={"credit_cost": 2.5}).status_code == 403

    html = staff_client.get("/").get_data(as_text=True)
    assert "financeSummaryPill" not in html
    assert "openFinanceModal()" not in html


def test_admin_sees_finance_pill_and_nav_item(admin_client):
    html = admin_client.get("/").get_data(as_text=True)
    assert 'id="financeSummaryPill"' in html
    assert "function openFinanceModal()" in html
    assert "Revenue &amp; Credits" in html or "Revenue & Credits" in html


def test_manual_entries_and_monthly_summary_aggregation(admin_client):
    cur_month = date.today().strftime("%Y-%m")
    today_iso = date.today().isoformat()

    r1 = admin_client.post(
        "/finance/entry",
        json={
            "entry_type": "revenue",
            "entry_date": today_iso,
            "subscriber_id": 1,
            "months": 1,
            "connections": 1,
            "amount": 15.0,
            "method": "PayPal",
            "notes": "Jan test",
        },
    )
    assert r1.status_code == 200 and r1.get_json()["ok"] is True

    r2 = admin_client.post(
        "/finance/entry",
        json={
            "entry_type": "credit_spend",
            "entry_date": today_iso,
            "userid": "alice01",
            "months": 3,
            "credits_used": 3,
            "method": "XUI Sync",
        },
    )
    assert r2.status_code == 200 and r2.get_json()["ok"] is True

    summary = admin_client.get(f"/finance/summary?month={cur_month}").get_json()
    cur = summary["current_month"]
    assert cur["month"] == cur_month
    assert cur["revenue"] == 15.0
    assert cur["credits_used"] == 3.0
    assert cur["credit_cost"] == 6.0  # 3 credits * default 2.00
    assert cur["net"] == 9.0
    assert cur["margin_pct"] == 60.0

    # Estimated run-rate from FakeStore active subscribers (Alice 1-conn + Bob 1-conn = 2 * $15 = $30, 2 XUI lines * $2 = $4)
    run = summary["estimated_run_rate"]
    assert run["active_subscribers"] == 2
    assert run["active_xui_lines"] == 2
    assert run["monthly_revenue"] == 30.0
    assert run["monthly_credit_cost"] == 4.0
    assert run["monthly_net"] == 26.0

    entries = summary["recent_entries"]
    assert len(entries) == 2

    # Delete one entry and verify 404 on missing id
    del_id = entries[0]["id"]
    assert admin_client.post(f"/finance/entry/{del_id}/delete").status_code == 200
    assert admin_client.post("/finance/entry/99999/delete").status_code == 404


def test_finance_settings_update_and_quick_extend_autolog(admin_client, store):
    resp = admin_client.post(
        "/finance/settings",
        json={
            "currency": "USD",
            "credit_cost": 2.50,
            "price_1m_1": 18.00,
            "price_1m_multi": 25.00,
            "price_3m_1": 50.00,
            "price_3m_multi": 70.00,
            "price_12m_1": 150.00,
            "price_12m_multi": 200.00,
            "auto_log_revenue": True,
        },
    )
    assert resp.status_code == 200
    cfg = resp.get_json()["config"]
    assert cfg["currency"] == "USD"
    assert cfg["credit_cost"] == 2.50
    assert cfg["price_3m_multi"] == 70.00

    # Subscriber #4 has connections=2 -> +3M should auto-log $70.00
    ext = admin_client.post("/extend/4", data={"months": "3"}, follow_redirects=False)
    assert ext.status_code in (302, 303)
    assert len(store.finance_ledger) == 1
    assert store.finance_ledger[0]["entry_type"] == "revenue"
    assert store.finance_ledger[0]["amount"] == 70.00

    # Explicit record_payment=0 skips revenue logging
    ext_comp = admin_client.post(
        "/extend/1",
        data={"months": "1", "record_payment": "0"},
        follow_redirects=False,
    )
    assert ext_comp.status_code in (302, 303)
    assert len(store.finance_ledger) == 1


def test_bulk_extend_shared_account_logs_one_credit_spend_and_two_revenues(admin_client, store, monkeypatch):
    # Add a second subscriber sharing 'staleuser1'
    today = date.today()
    store.subscribers.append(
        {
            "id": 5,
            "firstname": "Eve",
            "lastname": "Shared",
            "email": "eve@example.com",
            "userid": "staleuser1",
            "expirydate": (today - timedelta(days=5)).isoformat(),
            "connections": 1,
            "notes": "",
        }
    )

    extended_calls = []

    class FakeXUI:
        def extend_line(self, username, months, fallback_dt):
            extended_calls.append((username, months))
            return (10, "2027-01-01 00:00", "1", "Clean")

    monkeypatch.setattr(app_module, "get_verified_xui_client", lambda conn: FakeXUI())

    resp = admin_client.post(
        "/bulk-extend",
        data={
            "sub_ids": ["3", "5"],
            "months": "1",
            "record_payment_present": "1",
            "record_payment": "1",
        },
        follow_redirects=False,
    )
    assert resp.status_code in (302, 303)
    assert extended_calls == [("staleuser1", 1)]

    spends = [e for e in store.finance_ledger if e["entry_type"] == "credit_spend"]
    revs = [e for e in store.finance_ledger if e["entry_type"] == "revenue"]
    assert len(spends) == 1
    assert spends[0]["credits_used"] == 1.0
    assert spends[0]["amount"] == 2.0
    assert len(revs) == 2
    assert sum(r["amount"] for r in revs) == 30.0


def test_xui_extend_week_logs_credit_spend(admin_client, store, monkeypatch):
    class FakeXUI:
        def get_credits(self):
            return 20

        def extend_line(self, username, months, fallback_dt):
            return (11, "2027-03-01 00:00", "1", "Clean")

    monkeypatch.setattr(app_module, "get_verified_xui_client", lambda conn: FakeXUI())

    resp = admin_client.post(
        "/xui/extend-week",
        data={"usernames": ["alice01", "bob02"], "months": "3"},
        follow_redirects=False,
    )
    assert resp.status_code in (302, 303)

    spends = [e for e in store.finance_ledger if e["entry_type"] == "credit_spend"]
    assert len(spends) == 2
    assert sum(s["credits_used"] for s in spends) == 6.0
    assert sum(s["amount"] for s in spends) == 12.0
