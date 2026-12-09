from app.extensions import db
from app.models import Contact

from .conftest import make_application, make_company, make_contact


def test_create_contact(auth_client, user):
    company = make_company(user)
    response = auth_client.post(
        "/contacts/new",
        data={"full_name": "Paul Recruteur", "company_id": str(company.id), "position": "RH",
              "email": "paul@example.com", "linkedin_url": "https://www.linkedin.com/in/paul",
              "first_contact_date": "2026-01-01", "last_contact_date": "2026-01-10"},
    )
    assert response.status_code == 302
    contact = db.session.execute(db.select(Contact)).scalar_one()
    assert contact.company_id == company.id and contact.user_id == user.id


def test_contact_validation(auth_client, user):
    company = make_company(user)
    response = auth_client.post(
        "/contacts/new",
        data={"full_name": "", "company_id": "0", "first_contact_date": "2026-02-01", "last_contact_date": "2026-01-01"},
    )
    body = response.get_data(as_text=True)
    assert "Le nom est obligatoire" in body
    assert "Veuillez choisir une entreprise" in body
    assert "ne peut pas précéder" in body


def test_view_edit_delete_contact(auth_client, user):
    company = make_company(user)
    contact = make_contact(user, company)
    application = make_application(user, company, contact_id=contact.id)
    assert auth_client.get(f"/contacts/{contact.id}").status_code == 200

    response = auth_client.post(
        f"/contacts/{contact.id}/edit", data={"full_name": "Nouveau Nom", "company_id": str(company.id)}
    )
    assert response.status_code == 302
    db.session.refresh(contact)
    assert contact.full_name == "Nouveau Nom"

    assert auth_client.post(f"/contacts/{contact.id}/delete").status_code == 302
    assert db.session.get(Contact, contact.id) is None
    db.session.refresh(application)
    assert application.contact_id is None  # application kept, contact detached


def test_contact_search_and_company_filter(auth_client, user):
    c1 = make_company(user, "Alpha")
    c2 = make_company(user, "Beta")
    make_contact(user, c1, "Alice Alpha")
    make_contact(user, c2, "Bruno Beta")
    body = auth_client.get(f"/contacts/?company_id={c1.id}").get_data(as_text=True)
    assert "Alice Alpha" in body and "Bruno Beta" not in body
    body = auth_client.get("/contacts/?q=bruno&view=table").get_data(as_text=True)
    assert "Bruno Beta" in body and "Alice Alpha" not in body
