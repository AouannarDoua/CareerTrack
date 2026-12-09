from app.extensions import db
from app.models import User

from .conftest import PASSWORD, login, make_user


def register(client, **overrides):
    data = {
        "full_name": "Nadia Benali",
        "email": "nadia@example.com",
        "password": "Secret123",
        "confirm_password": "Secret123",
    }
    data.update(overrides)
    return client.post("/auth/register", data=data)


def test_register_creates_user_with_hashed_password(client, app):
    response = register(client)
    assert response.status_code == 302
    assert response.location.endswith("/dashboard/")
    user = db.session.execute(db.select(User).filter_by(email="nadia@example.com")).scalar_one()
    assert user.password_hash != "Secret123"
    assert user.check_password("Secret123")
    # The new user is logged in
    assert client.get("/dashboard/").status_code == 200


def test_register_normalises_email_case(client, app):
    register(client, email="Nadia@Example.COM")
    assert db.session.execute(db.select(User).filter_by(email="nadia@example.com")).scalar_one()


def test_register_rejects_duplicate_email(client, user):
    response = register(client, email=user.email)
    assert response.status_code == 200
    assert "Un compte existe déjà" in response.get_data(as_text=True)
    assert db.session.scalar(db.select(db.func.count(User.id))) == 1


def test_register_validation_errors(client, app):
    response = register(client, password="short", confirm_password="short")
    assert "au moins 8 caractères" in response.get_data(as_text=True)
    response = register(client, confirm_password="Different123")
    assert "ne correspondent pas" in response.get_data(as_text=True)
    response = register(client, email="not-an-email")
    assert "Adresse e-mail invalide" in response.get_data(as_text=True)
    response = register(client, full_name="")
    assert "obligatoire" in response.get_data(as_text=True)
    assert db.session.scalar(db.select(db.func.count(User.id))) == 0


def test_login_success_and_failure(client, user):
    bad = login(client, password="WrongPass1")
    assert bad.status_code == 401
    assert "incorrect" in bad.get_data(as_text=True)
    good = login(client)
    assert good.status_code == 302
    assert client.get("/dashboard/").status_code == 200


def test_login_remember_me_sets_cookie(client, user):
    response = login(client, remember=True)
    cookies = response.headers.getlist("Set-Cookie")
    assert any(c.startswith("remember_token=") for c in cookies)


def test_login_ignores_external_next_url(client, user):
    response = client.post(
        "/auth/login?next=https://evil.example.com/",
        data={"email": user.email, "password": PASSWORD},
    )
    assert response.status_code == 302
    assert "evil.example.com" not in response.location


def test_login_rate_limiting(client, user):
    for _ in range(5):
        assert login(client, password="WrongPass1").status_code == 401
    blocked = login(client)  # even the right password is refused while locked
    assert blocked.status_code == 429
    assert "Trop de tentatives" in blocked.get_data(as_text=True)


def test_logout_requires_post(auth_client):
    assert auth_client.get("/auth/logout").status_code == 405
    response = auth_client.post("/auth/logout")
    assert response.status_code == 302
    assert auth_client.get("/dashboard/").status_code == 302


def test_authenticated_user_is_redirected_from_login(auth_client):
    assert auth_client.get("/auth/login").status_code == 302


def test_user_initials(app):
    user = make_user(email="z@example.com", full_name="Marie Claire Dupont")
    assert user.initials == "MD"
