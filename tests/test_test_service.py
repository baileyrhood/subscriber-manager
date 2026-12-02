"""Test Service bridge / credential regression tests."""


def test_staff_can_open_test_service(staff_client):
    resp = staff_client.post(
        "/test-service",
        data={"username": "testplayer", "password": ""},
    )
    assert resp.status_code == 200
    html = resp.get_data(as_text=True)
    assert "login.php" in html
    assert "testplayer" in html
    assert 'name="password"' in html
    # Top-level login (no hidden iframe auth target)
    assert "webplayerAuthFrame" not in html
    assert "iptv-test-service-armed" in html
    assert "category=88" in html


def test_admin_test_service_uses_env_password_when_blank(admin_client):
    resp = admin_client.post(
        "/test-service",
        data={"username": "", "password": ""},
    )
    assert resp.status_code == 200
    html = resp.get_data(as_text=True)
    assert 'value="testplayer"' in html
    assert 'value="testplayer-pass"' in html
    assert "https://iptvottawa.ca/webplayer/login.php" in html


def test_test_service_override_username(admin_client):
    resp = admin_client.post(
        "/test-service",
        data={"username": "custom-user", "password": "custom-pass"},
    )
    assert resp.status_code == 200
    html = resp.get_data(as_text=True)
    assert 'value="custom-user"' in html
    assert 'value="custom-pass"' in html


def test_index_exposes_test_service_modal(staff_client):
    resp = staff_client.get("/")
    html = resp.get_data(as_text=True)
    assert "testServiceModal" in html
    assert "launchTestServicePopup" in html
    assert "iptv-test-service-armed" in html
