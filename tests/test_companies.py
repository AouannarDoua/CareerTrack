from app.extensions import db
from app.models import Company

from .conftest import make_application, make_company, make_contact


def test_create_company(auth_client, user):
    response = auth_client.post(
        "/companies/new",
        data={"name": "Nova Corp", "sector": "IA", "city": "Lyon", "country": "France",
              "website": "https://nova.example.com", "email": "rh@nova.example.com", "phone": "+33 4 00 00 00 00"},
    )
    assert response.status_code == 302
    company = db.session.execute(db.select(Company)).scalar_one()
    assert company.name == "Nova Corp" and company.user_id == user.id


def test_company_validation(auth_client):
    response = auth_client.post(
        "/companies/new", data={"name": "", "website": "ftp://bad", "email": "bad", "phone": "abc"}
    )
    body = response.get_data(as_text=True)
    assert "Le nom est obligatoire" in body
    assert "URL valide" in body
    assert "Adresse e-mail invalide" in body
    assert "Numéro de téléphone invalide" in body
    assert db.session.scalar(db.select(db.func.count(Company.id))) == 0


def test_view_edit_company(auth_client, user):
    company = make_company(user)
    make_application(user, company)
    page = auth_client.get(f"/companies/{company.id}").get_data(as_text=True)
    assert "Historique des candidatures" in page and "Statistiques par statut" in page
    response = auth_client.post(f"/companies/{company.id}/edit", data={"name": "Renamed"})
    assert response.status_code == 302
    db.session.refresh(company)
    assert company.name == "Renamed"


def test_delete_company_without_links(auth_client, user):
    company = make_company(user)
    assert auth_client.post(f"/companies/{company.id}/delete").status_code == 302
    assert db.session.get(Company, company.id) is None


def test_delete_company_with_links_is_blocked(auth_client, user):
    with_app = make_company(user, "With app")
    make_application(user, with_app)
    with_contact = make_company(user, "With contact")
    make_contact(user, with_contact)
    for company in (with_app, with_contact):
        response = auth_client.post(f"/companies/{company.id}/delete", follow_redirects=True)
        assert "Impossible de supprimer" in response.get_data(as_text=True)
        assert db.session.get(Company, company.id) is not None


def test_company_search_filter_pagination(auth_client, user):
    make_company(user, "Gamma IA", sector="IA", country="France")
    make_company(user, "Delta Cloud", sector="Cloud", country="Maroc")
    for i in range(11):
        make_company(user, f"Filler {i:02d}", sector="Autre")
    assert "Gamma IA" in auth_client.get("/companies/?q=gamma").get_data(as_text=True)
    body = auth_client.get("/companies/?country=Maroc").get_data(as_text=True)
    assert "Delta Cloud" in body and "Gamma IA" not in body
    body = auth_client.get("/companies/?sector=IA").get_data(as_text=True)
    assert "Gamma IA" in body and "Delta Cloud" not in body
    assert "sur 13 entreprises" in auth_client.get("/companies/").get_data(as_text=True)
    assert "Filler 10" in auth_client.get("/companies/?page=2").get_data(as_text=True)
