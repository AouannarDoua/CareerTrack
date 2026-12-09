"""Strict data isolation: a user can never read or change another user's data."""
import pytest

from app.extensions import db
from app.models import Application, Company, Contact, Reminder
from app.models import OwnershipError

from .conftest import make_application, make_company, make_contact, make_reminder


@pytest.fixture()
def foreign_data(other_user):
    company = make_company(other_user, "Secret Corp")
    contact = make_contact(other_user, company, "Secret Contact")
    application = make_application(other_user, company, "Secret Job")
    reminder = make_reminder(other_user, "Secret Reminder", application_id=application.id)
    return {"company": company, "contact": contact, "application": application, "reminder": reminder}


def test_lists_do_not_show_other_users_data(auth_client, foreign_data):
    for url in ("/applications/", "/applications/kanban", "/companies/", "/contacts/", "/reminders/?tab=upcoming",
                "/dashboard/"):
        body = auth_client.get(url).get_data(as_text=True)
        assert "Secret" not in body, url


def test_direct_object_access_returns_404(auth_client, foreign_data):
    a, c, ct, r = (foreign_data[k].id for k in ("application", "company", "contact", "reminder"))
    get_urls = [f"/applications/{a}", f"/applications/{a}/edit", f"/companies/{c}", f"/companies/{c}/edit",
                f"/contacts/{ct}", f"/contacts/{ct}/edit", f"/reminders/{r}/edit", f"/api/companies/{c}/contacts"]
    for url in get_urls:
        assert auth_client.get(url).status_code == 404, url
    post_urls = [f"/applications/{a}/delete", f"/applications/{a}/status", f"/companies/{c}/delete",
                 f"/contacts/{ct}/delete", f"/reminders/{r}/delete", f"/reminders/{r}/toggle"]
    for url in post_urls:
        assert auth_client.post(url, data={"status": "accepted"}).status_code == 404, url


def test_api_cannot_modify_other_users_data(auth_client, foreign_data):
    a = foreign_data["application"].id
    r = foreign_data["reminder"].id
    assert auth_client.post(f"/api/applications/{a}/status", json={"status": "accepted"}).status_code == 404
    assert auth_client.post("/api/kanban/move", json={"application_id": a, "status": "accepted"}).status_code == 404
    assert auth_client.post(f"/api/reminders/{r}/complete", json={}).status_code == 404
    db.session.refresh(foreign_data["application"])
    db.session.refresh(foreign_data["reminder"])
    assert foreign_data["application"].status == "applied"
    assert foreign_data["reminder"].is_completed is False


def test_forms_reject_foreign_relations(auth_client, user, foreign_data):
    own_company = make_company(user, "Mine")
    response = auth_client.post(
        "/applications/new",
        data={"job_title": "Hack", "company_id": str(foreign_data["company"].id), "contact_id": "0", "domain": "ml",
              "contract_type": "pfe", "work_mode": "remote", "source": "linkedin", "status": "applied", "priority": "low"},
    )
    assert response.status_code == 200  # form redisplayed with an error
    response = auth_client.post(
        "/applications/new",
        data={"job_title": "Hack", "company_id": str(own_company.id), "contact_id": str(foreign_data["contact"].id),
              "domain": "ml", "contract_type": "pfe", "work_mode": "remote", "source": "linkedin",
              "status": "applied", "priority": "low"},
    )
    assert response.status_code == 200
    response = auth_client.post(
        "/contacts/new", data={"full_name": "Hack", "company_id": str(foreign_data["company"].id)}
    )
    assert response.status_code == 200
    response = auth_client.post(
        "/reminders/new",
        data={"title": "Hack", "reminder_type": "other", "reminder_date": "2026-01-01T10:00",
              "application_id": str(foreign_data["application"].id)},
    )
    assert response.status_code == 200
    assert db.session.scalar(db.select(db.func.count(Application.id)).where(Application.user_id == user.id)) == 0
    assert db.session.scalar(db.select(db.func.count(Contact.id)).where(Contact.user_id == user.id)) == 0
    assert db.session.scalar(db.select(db.func.count(Reminder.id)).where(Reminder.user_id == user.id)) == 0


def test_model_layer_refuses_cross_user_links(app, user, foreign_data):
    db.session.add(Application(user_id=user.id, company_id=foreign_data["company"].id, job_title="x",
                               domain="ml", contract_type="pfe", work_mode="remote", source="linkedin",
                               status="applied", priority="low"))
    with pytest.raises(OwnershipError):
        db.session.flush()
    db.session.rollback()
    assert db.session.scalar(db.select(db.func.count(Company.id))) == 1


def test_account_deletion_removes_only_own_data(auth_client, user, foreign_data):
    company = make_company(user, "Mine")
    application = make_application(user, company)
    make_reminder(user, "Mine", application_id=application.id)
    response = auth_client.post("/profile/delete", data={"password": "Password123", "confirmation": "SUPPRIMER"})
    assert response.status_code == 302
    assert db.session.scalar(db.select(db.func.count(Application.id))) == 1  # only the other user's
    assert db.session.get(Company, foreign_data["company"].id) is not None
