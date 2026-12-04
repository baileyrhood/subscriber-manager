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
