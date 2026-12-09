from app.extensions import db
from app.models import User

from .conftest import PASSWORD, login, make_user


def test_profile_page(auth_client):
    body = auth_client.get("/profile/").get_data(as_text=True)
    assert "Membre depuis" in body


def test_update_profile(auth_client, user):
    response = auth_client.post("/profile/update", data={"full_name": "Alice  Nouvelle", "email": "ALICE2@example.com"})
    assert response.status_code == 302
    db.session.refresh(user)
    assert user.full_name == "Alice Nouvelle"
    assert user.email == "alice2@example.com"


def test_update_profile_rejects_taken_email(auth_client, user):
    make_user(email="taken@example.com")
    response = auth_client.post("/profile/update", data={"full_name": "Alice", "email": "taken@example.com"})
    assert response.status_code == 400
    assert "déjà utilisée" in response.get_data(as_text=True)


def test_change_password(auth_client, user, client):
    bad = auth_client.post("/profile/password", data={"current_password": "wrong", "new_password": "NewPass123",
                                                      "confirm_password": "NewPass123"})
    assert bad.status_code == 400
    ok = auth_client.post("/profile/password", data={"current_password": PASSWORD, "new_password": "NewPass123",
                                                     "confirm_password": "NewPass123"})
    assert ok.status_code == 302
    db.session.refresh(user)
    assert user.check_password("NewPass123")


def test_change_theme_form_and_api(auth_client, user):
    auth_client.post("/profile/theme", data={"theme": "dark"})
    db.session.refresh(user)
    assert user.theme == "dark"
    assert 'data-bs-theme="dark"' in auth_client.get("/dashboard/").get_data(as_text=True)
    assert auth_client.post("/api/theme", json={"theme": "light"}).status_code == 200
    db.session.refresh(user)
    assert user.theme == "light"
    assert auth_client.post("/api/theme", json={"theme": "pink"}).status_code == 422


def test_delete_account_requires_password_and_confirmation(auth_client, user, client):
    bad = auth_client.post("/profile/delete", data={"password": "wrong", "confirmation": "SUPPRIMER"})
    assert bad.status_code == 400
    bad = auth_client.post("/profile/delete", data={"password": PASSWORD, "confirmation": "oui"})
    assert bad.status_code == 400
    assert db.session.get(User, user.id) is not None
    ok = auth_client.post("/profile/delete", data={"password": PASSWORD, "confirmation": "SUPPRIMER"})
    assert ok.status_code == 302
    assert db.session.scalar(db.select(db.func.count(User.id))) == 0
    assert login(client).status_code == 401
