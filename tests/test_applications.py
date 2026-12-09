from datetime import date

from app.extensions import db
from app.models import Application

from .conftest import make_application, make_company, make_contact


def application_payload(company, **overrides):
    data = {
        "job_title": "Stage PFE — Data Scientist",
        "company_id": str(company.id),
        "contact_id": "0",
        "domain": "data_science",
        "contract_type": "pfe",
        "description": "Missions data",
        "city": "Paris",
        "country": "France",
        "work_mode": "hybrid",
        "offer_url": "https://jobs.example.com/offre-1",
        "source": "linkedin",
        "publication_date": "2026-01-01",
        "application_date": "2026-01-05",
        "deadline": "2026-02-01",
        "interview_date": "2026-01-20T14:30",
        "follow_up_date": "2026-01-15",
        "status": "applied",
        "priority": "high",
        "notes": "Note perso",
    }
    data.update(overrides)
    return data


def test_create_application(auth_client, user):
    company = make_company(user)
    contact = make_contact(user, company)
    response = auth_client.post(
        "/applications/new", data=application_payload(company, contact_id=str(contact.id))
    )
    assert response.status_code == 302
    application = db.session.execute(db.select(Application)).scalar_one()
    assert application.job_title == "Stage PFE — Data Scientist"
    assert application.user_id == user.id
    assert application.contact_id == contact.id
    assert application.interview_date.hour == 14
    assert application.created_at is not None and application.updated_at is not None


def test_create_application_validation(auth_client, user):
    company = make_company(user)
    response = auth_client.post("/applications/new", data=application_payload(company, job_title="", company_id="0"))
    body = response.get_data(as_text=True)
    assert response.status_code == 200
    assert "obligatoire" in body
    assert "Veuillez choisir une entreprise" in body
    response = auth_client.post("/applications/new", data=application_payload(company, offer_url="javascript:alert(1)"))
    assert "URL valide" in response.get_data(as_text=True)
    response = auth_client.post("/applications/new", data=application_payload(company, status="hacked"))
    assert "Not a valid choice" in response.get_data(as_text=True) or "choix" in response.get_data(as_text=True).lower()
    response = auth_client.post(
        "/applications/new", data=application_payload(company, publication_date="2026-02-01", application_date="2026-01-01")
    )
    assert "ne peut pas précéder" in response.get_data(as_text=True)
    assert db.session.scalar(db.select(db.func.count(Application.id))) == 0


def test_contact_must_belong_to_selected_company(auth_client, user):
    company_a = make_company(user, "A Corp")
    company_b = make_company(user, "B Corp")
    contact_b = make_contact(user, company_b)
    response = auth_client.post(
        "/applications/new", data=application_payload(company_a, contact_id=str(contact_b.id))
    )
    assert "appartient pas" in response.get_data(as_text=True)


def test_view_edit_delete_application(auth_client, user):
    company = make_company(user)
    application = make_application(user, company)
    assert auth_client.get(f"/applications/{application.id}").status_code == 200

    response = auth_client.post(
        f"/applications/{application.id}/edit",
        data=application_payload(company, job_title="Titre modifié", status="interview"),
    )
    assert response.status_code == 302
    db.session.refresh(application)
    assert application.job_title == "Titre modifié"
    assert application.status == "interview"

    assert auth_client.get(f"/applications/{application.id}/delete").status_code == 405
    response = auth_client.post(f"/applications/{application.id}/delete")
    assert response.status_code == 302
    assert db.session.get(Application, application.id) is None


def test_list_search_filter_sort_and_pagination(auth_client, user):
    company = make_company(user, "Zeta Analytics")
    other = make_company(user, "Alpha Labs")
    make_application(user, company, "Platform Engineer", status="applied", priority="low")
    make_application(user, other, "ML Engineer", status="interview", priority="high")
    for i in range(12):
        make_application(user, company, f"Stage numéro {i}", status="to_apply")

    body = auth_client.get("/applications/?q=engineer").get_data(as_text=True)
    assert "Platform Engineer" in body and "ML Engineer" in body and "Stage numéro" not in body

    body = auth_client.get("/applications/?status=interview").get_data(as_text=True)
    assert "ML Engineer" in body and "Platform Engineer" not in body

    body = auth_client.get("/applications/?q=alpha").get_data(as_text=True)  # company name search
    assert "ML Engineer" in body

    body = auth_client.get("/applications/?sort=priority_desc&q=engineer").get_data(as_text=True)
    assert body.index("ML Engineer") < body.index("Platform Engineer")

    page1 = auth_client.get("/applications/").get_data(as_text=True)
    page2 = auth_client.get("/applications/?page=2").get_data(as_text=True)
    assert "sur 14 candidatures" in page1
    assert "11–14 sur 14" in page2

    # Search terms with SQL wildcards are escaped
    assert auth_client.get("/applications/?q=%25").status_code == 200


def test_quick_status_change_api(auth_client, user):
    application = make_application(user, make_company(user), status="to_apply", application_date=None)
    response = auth_client.post(f"/api/applications/{application.id}/status", json={"status": "applied"})
    assert response.status_code == 200
    assert response.get_json()["status"] == "applied"
    db.session.refresh(application)
    assert application.status == "applied"
    assert application.application_date == date.today()  # filled automatically

    bad = auth_client.post(f"/api/applications/{application.id}/status", json={"status": "nope"})
    assert bad.status_code == 422
    db.session.refresh(application)
    assert application.status == "applied"


def test_kanban_move_api(auth_client, user):
    application = make_application(user, make_company(user), status="applied")
    response = auth_client.post("/api/kanban/move", json={"application_id": application.id, "status": "accepted"})
    assert response.status_code == 200
    assert response.get_json()["ok"] is True
    db.session.refresh(application)
    assert application.status == "accepted"
    assert auth_client.post("/api/kanban/move", json={"application_id": "abc", "status": "accepted"}).status_code == 422
    assert auth_client.post("/api/kanban/move", json={"application_id": 999999, "status": "accepted"}).status_code == 404
    assert auth_client.get("/applications/kanban").status_code == 200


def test_status_change_form_fallback(auth_client, user):
    application = make_application(user, make_company(user))
    response = auth_client.post(f"/applications/{application.id}/status", data={"status": "rejected"})
    assert response.status_code == 302
    db.session.refresh(application)
    assert application.status == "rejected"


def test_company_contacts_api(auth_client, user):
    company = make_company(user)
    make_contact(user, company, "Zoé Martin")
    data = auth_client.get(f"/api/companies/{company.id}/contacts").get_json()
    assert [c["full_name"] for c in data["contacts"]] == ["Zoé Martin"]
