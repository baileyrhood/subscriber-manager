"""XUI automated PHPSESSID login regression tests (HTTP mocked)."""

from unittest.mock import MagicMock, patch

import pytest

from xui_client import XUIClient, XUIClientError
import app as app_module


def _cookie_jar(phpsessid):
    jar = MagicMock()
    jar.get.return_value = phpsessid

    class _Cookie:
        name = "PHPSESSID"
        value = phpsessid

    jar.__iter__ = lambda self: iter([_Cookie()])
    return jar


@patch("xui_client.requests.Session")
def test_xui_login_returns_phpsessid(mock_session_cls):
    session = MagicMock()
    mock_session_cls.return_value = session
    session.cookies = _cookie_jar("abc123session")

    login_page = MagicMock(
        url="https://iptvottawa.ca/SCHSEGZi/login",
        text='<input name="password">',
        status_code=200,
    )
    after_login = MagicMock(
        url="https://iptvottawa.ca/SCHSEGZi/dashboard",
        text="<html>dashboard</html>",
        status_code=200,
    )
    dash = MagicMock(
        url="https://iptvottawa.ca/SCHSEGZi/dashboard",
        text="<html>ok</html>",
        status_code=200,
    )

    session.get.side_effect = [login_page, dash]
    session.post.return_value = after_login

    sid = XUIClient.login("reseller", "secret")
    assert sid == "abc123session"
    posted = session.post.call_args
    assert posted.kwargs["data"]["username"] == "reseller"
    assert posted.kwargs["data"]["password"] == "secret"
    assert posted.kwargs["data"]["login"] == "Login"


@patch("xui_client.requests.Session")
def test_xui_login_rejects_bad_credentials(mock_session_cls):
    session = MagicMock()
    mock_session_cls.return_value = session
    session.cookies = _cookie_jar("ignored")

    login_page = MagicMock(
        url="https://iptvottawa.ca/SCHSEGZi/login",
        text='name="password"',
        status_code=200,
    )
    failed = MagicMock(
        url="https://iptvottawa.ca/SCHSEGZi/login",
        text='name="password"',
        status_code=200,
    )
    session.get.return_value = login_page
    session.post.return_value = failed

    with pytest.raises(XUIClientError, match="login failed"):
        XUIClient.login("reseller", "wrong")


def test_xui_login_requires_credentials():
    with pytest.raises(XUIClientError, match="required"):
        XUIClient.login("", "")


def test_xui_session_login_action_saves_cookie(admin_client, store, monkeypatch):
    monkeypatch.setattr(
        app_module.XUIClient,
        "login",
        staticmethod(lambda username, password: "fresh-sid-999"),
    )
    monkeypatch.setattr(app_module.XUIClient, "verify_session", lambda self: True)
    monkeypatch.setattr(app_module.XUIClient, "get_credits", lambda self: 42)
    monkeypatch.setattr(
        app_module.XUIClient,
        "__init__",
        lambda self, phpsessid: setattr(self, "phpsessid", phpsessid),
    )

    resp = admin_client.post(
        "/xui-session",
        data={
            "action_type": "login",
            "xui_enabled": "on",
            "xui_username": "reseller",
            "xui_password": "secret",
            "remember_xui_credentials": "on",
        },
        follow_redirects=False,
    )
    assert resp.status_code in (302, 303)
    assert store.settings.get("xui_phpsessid") == "fresh-sid-999"
    assert store.settings.get("xui_username") == "reseller"
    assert store.settings.get("xui_password") == "secret"


def test_get_verified_refreshes_expired_session(store, monkeypatch):
    store.settings["xui_phpsessid"] = "expired-sid"

    class FlakyClient:
        DEFAULT_BASE_URL = XUIClient.DEFAULT_BASE_URL

        def __init__(self, phpsessid):
            self.phpsessid = phpsessid

        def verify_session(self):
            if self.phpsessid == "expired-sid":
                raise app_module.XUIClientError("expired")
            return True

        def get_credits(self):
            return 7

        @staticmethod
        def login(username, password):
            return "new-sid"

    monkeypatch.setenv("XUI_USERNAME", "reseller")
    monkeypatch.setenv("XUI_PASSWORD", "secret")
    monkeypatch.setattr(app_module, "XUIClient", FlakyClient)

    client = app_module.get_verified_xui_client(store.connection())
    assert client.phpsessid == "new-sid"
    assert store.settings["xui_phpsessid"] == "new-sid"


def test_admin_xui_modal_has_login_fields(admin_client):
    html = admin_client.get("/").get_data(as_text=True)
    assert 'name="xui_username"' in html
    assert 'name="xui_password"' in html
    assert 'value="login"' in html
    assert "Sign in &amp; Save Session" in html
    assert 'name="remember_xui_credentials"' in html


@patch("xui_client.requests.Session")
def test_disable_line_calls_xui_api(mock_session_cls):
    session = MagicMock()
    mock_session_cls.return_value = session
    session.cookies = _cookie_jar("sess")

    verify = MagicMock(url="https://panel.example/dashboard", text="<html>ok</html>", status_code=200)
    action = MagicMock(url="https://panel.example/api", text='{"result":true}', status_code=200)
    # find_line_id path: lines JSON search
    lines = MagicMock(
        url="https://panel.example/api",
        text='{"data":[{"id":"43824","username":"goneuser"}]}',
        status_code=200,
    )

    client = XUIClient("sess")
    # bypass verify_session network; stub find_line_id
    client.verify_session = lambda: True
    client.find_line_id = lambda username: "43824"
    client.session = session
    session.get.return_value = action

    result = client.disable_line(username="goneuser")
    assert result["ok"] is True
    assert result["action"] == "disable"
    assert result["line_id"] == "43824"
    called = session.get.call_args
    assert called.kwargs["params"]["action"] == "line"
    assert called.kwargs["params"]["sub"] == "disable"
    assert called.kwargs["params"]["user_id"] == "43824"


@patch("xui_client.requests.Session")
def test_delete_line_calls_xui_api(mock_session_cls):
    session = MagicMock()
    mock_session_cls.return_value = session
    client = XUIClient("sess")
    client.verify_session = lambda: True
    client.session = session
    session.get.return_value = MagicMock(
        url="https://panel.example/api", text="", status_code=200
    )
    result = client.delete_line(line_id="43824")
    assert result["ok"] is True
    assert result["action"] == "delete"
    params = session.get.call_args.kwargs["params"]
    assert params == {"action": "line", "sub": "delete", "user_id": "43824"}

