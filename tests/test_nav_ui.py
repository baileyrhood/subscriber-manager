"""Dashboard nav / modal markup regressions caught in HTML."""


def test_admin_dropdown_groups_present(admin_client):
    html = admin_client.get("/").get_data(as_text=True)
    for label in ("XUI", "Subscribers", "Email", "Service", "System"):
        assert label in html
    assert "toggleNavDropdown" in html
    assert "staleOnetimeEmailModal" in html
    assert "Enter email" in html or "Email users" in html
    assert "openStaleXuiModal" in html
    assert "openRestoreDbModal" in html


def test_staff_nav_limited(staff_client):
    html = staff_client.get("/").get_data(as_text=True)
    assert "Subscribers" in html
    assert "Service" in html
    assert "<span>XUI</span>" not in html
    assert "<span>System</span>" not in html
    assert "<span>Email</span>" not in html
    assert "closeAllNavDropdowns(); openStaleXuiModal()" not in html
    assert "closeAllNavDropdowns(); openRestoreDbModal()" not in html
    assert "closeAllNavDropdowns(); openAnnouncementModal()" not in html
