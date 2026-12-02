"""Login, session, and staff vs admin permission regression tests."""


def test_login_page_loads(client):
    resp = client.get("/login")
    assert resp.status_code == 200
    assert b"password" in resp.data.lower()


def test_unauthenticated_redirects_to_login(client):
    resp = client.get("/", follow_redirects=False)
    assert resp.status_code in (302, 303)
    assert "/login" in (resp.headers.get("Location") or "")


def test_admin_login_success(client):
    resp = client.post(
        "/login",
        data={"username": "admin", "password": "test-admin-pass"},
        follow_redirects=False,
    )
    assert resp.status_code in (302, 303)
    with client.session_transaction() as sess:
        assert sess.get("authenticated") is True
        assert sess.get("role") == "admin"
        assert sess.get("user") == "admin"


def test_staff_login_success(client):
    resp = client.post(
        "/login",
        data={"username": "ryan", "password": "test-staff-pass"},
        follow_redirects=False,
    )
    assert resp.status_code in (302, 303)
    with client.session_transaction() as sess:
        assert sess.get("role") == "staff"
        assert sess.get("user") == "ryan"


def test_bad_password_rejected(client):
    resp = client.post(
        "/login",
        data={"username": "admin", "password": "wrong"},
        follow_redirects=True,
    )
    assert resp.status_code == 200
    assert b"Invalid username or password" in resp.data
    with client.session_transaction() as sess:
        assert not sess.get("authenticated")


def test_staff_blocked_from_backup(staff_client):
    resp = staff_client.get("/backup-db", follow_redirects=False)
    assert resp.status_code == 403
    assert b"admin" in resp.data.lower()


def test_staff_blocked_from_stale_xui(staff_client):
    resp = staff_client.get("/xui/stale-accounts")
    assert resp.status_code == 403
    data = resp.get_json()
    assert data and "admin" in data.get("error", "").lower()


def test_staff_blocked_from_system_status(staff_client):
    resp = staff_client.get("/system-status")
    assert resp.status_code == 403


def test_staff_can_open_index(staff_client):
    resp = staff_client.get("/")
    html = resp.get_data(as_text=True)
    assert resp.status_code == 200
    assert "Subscriber Manager" in html
    assert "Test Service" in html
    # Nav triggers only (shared modal/JS markup may still be present)
    assert "<span>XUI</span>" not in html
    assert "<span>System</span>" not in html
    assert "closeAllNavDropdowns(); openStaleXuiModal()" not in html
    assert "closeAllNavDropdowns(); openRestoreDbModal()" not in html


def test_admin_can_open_index(admin_client):
    resp = admin_client.get("/")
    assert resp.status_code == 200
    assert b"Expired XUI" in resp.data
    assert b"Restore DB" in resp.data
    assert b"nav-dd-btn" in resp.data


def test_logout_clears_session(admin_client):
    resp = admin_client.get("/logout", follow_redirects=False)
    assert resp.status_code in (302, 303)
    with admin_client.session_transaction() as sess:
        assert not sess.get("authenticated")
