import re

import pytest

from app import create_app
from app.extensions import db

from .conftest import PASSWORD, make_application, make_company, make_user

PRIVATE_PAGES = [
    "/dashboard/", "/applications/", "/applications/kanban", "/applications/new", "/companies/", "/companies/new",
    "/contacts/", "/contacts/new", "/reminders/", "/reminders/new", "/calendar/", "/analytics/", "/profile/",
    "/applications/export/csv", "/applications/export/xlsx",
]
PRIVATE_API = ["/api/stats", "/api/notifications", "/api/calendar/events", "/api/companies/1/contacts"]


@pytest.mark.parametrize("url", PRIVATE_PAGES)
def test_private_pages_redirect_to_login(client, url):
    response = client.get(url)
    assert response.status_code == 302
    assert "/auth/login" in response.location


@pytest.mark.parametrize("url", PRIVATE_API)
def test_private_api_returns_401_json(client, url):
    response = client.get(url)
    assert response.status_code == 401
    assert response.get_json()["ok"] is False


def test_public_pages(client):
    assert client.get("/").status_code == 200
    assert client.get("/auth/login").status_code == 200
    assert client.get("/auth/register").status_code == 200


def test_custom_error_pages(auth_client):
    response = auth_client.get("/does-not-exist")
    assert response.status_code == 404
    assert "Page introuvable" in response.get_data(as_text=True)
    assert auth_client.get("/api/nothing").get_json()["ok"] is False


def test_security_headers(client):
    headers = client.get("/").headers
    assert headers["X-Content-Type-Options"] == "nosniff"
    assert headers["X-Frame-Options"] == "DENY"
    assert "default-src 'self'" in headers["Content-Security-Policy"]


def test_xss_is_escaped(auth_client, user):
    company = make_company(user, "<script>alert('x')</script>")
    make_application(user, company, "<img src=x onerror=alert(1)>")
    body = auth_client.get("/applications/").get_data(as_text=True)
    assert "<script>alert('x')</script>" not in body
    assert "&lt;script&gt;" in body
    assert "<img src=x onerror=alert(1)>" not in body


def test_sql_injection_attempt_is_harmless(auth_client, user):
    make_application(user, make_company(user), "Legit job")
    response = auth_client.get("/applications/?q=' OR 1=1 --")
    assert response.status_code == 200
    assert "Legit job" not in response.get_data(as_text=True)


# ---------------------------------------------------------------- CSRF -------------
@pytest.fixture()
def csrf_app():
    application = create_app("testing")
    application.config["WTF_CSRF_ENABLED"] = True
    with application.app_context():
        db.drop_all()
        db.create_all()
        yield application
        db.session.remove()
        db.drop_all()


def _token(html):
    match = re.search(r'name="csrf-token" content="([^"]+)"', html)
    assert match
    return match.group(1)


def test_csrf_blocks_form_post_without_token(csrf_app):
    client = csrf_app.test_client()
    response = client.post("/auth/register", data={"full_name": "X Y", "email": "x@example.com",
                                                   "password": "Secret123", "confirm_password": "Secret123"})
    assert response.status_code == 400
    assert "CSRF" in response.get_data(as_text=True)


def test_csrf_allows_form_post_with_token(csrf_app):
    make_user()
    client = csrf_app.test_client()
    token = _token(client.get("/auth/login").get_data(as_text=True))
    response = client.post("/auth/login", data={"email": "alice@example.com", "password": PASSWORD, "csrf_token": token})
    assert response.status_code == 302


def test_csrf_protects_json_api(csrf_app):
    user = make_user()
    application = make_application(user, make_company(user))
    client = csrf_app.test_client()
    token = _token(client.get("/auth/login").get_data(as_text=True))
    client.post("/auth/login", data={"email": user.email, "password": PASSWORD, "csrf_token": token})
    token = _token(client.get("/dashboard/").get_data(as_text=True))

    url = f"/api/applications/{application.id}/status"
    without = client.post(url, json={"status": "accepted"})
    assert without.status_code == 400
    assert without.get_json()["ok"] is False
    with_token = client.post(url, json={"status": "accepted"}, headers={"X-CSRFToken": token})
    assert with_token.status_code == 200
