"""Pytest fixtures.

The tests use TestingConfig: an in-memory SQLite database by default, or the
dedicated MySQL database given by TEST_DATABASE_URL. The main database is
never touched.
"""
import os
import sys
from datetime import date, datetime, timedelta

import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app import create_app  # noqa: E402
from app.extensions import db  # noqa: E402
from app.models import Application, Company, Contact, Reminder, User  # noqa: E402

PASSWORD = "Password123"


@pytest.fixture()
def app():
    application = create_app("testing")
    with application.app_context():
        db.drop_all()
        db.create_all()
        yield application
        db.session.remove()
        db.drop_all()


@pytest.fixture()
def client(app):
    return app.test_client()


def make_user(email="alice@example.com", full_name="Alice Martin", password=PASSWORD):
    user = User(full_name=full_name, email=email, theme="light")
    user.set_password(password)
    db.session.add(user)
    db.session.commit()
    return user


def login(client, email="alice@example.com", password=PASSWORD, remember=False):
    data = {"email": email, "password": password}
    if remember:
        data["remember"] = "y"
    return client.post("/auth/login", data=data)


def make_company(user, name="Acme Data", **kwargs):
    company = Company(user_id=user.id, name=name, **kwargs)
    db.session.add(company)
    db.session.commit()
    return company


def make_contact(user, company, full_name="Jean Recruteur", **kwargs):
    contact = Contact(user_id=user.id, company_id=company.id, full_name=full_name, **kwargs)
    db.session.add(contact)
    db.session.commit()
    return contact


def make_application(user, company, job_title="Stage PFE Data", status="applied", **kwargs):
    defaults = {
        "domain": "data_science",
        "contract_type": "pfe",
        "work_mode": "hybrid",
        "source": "linkedin",
        "priority": "medium",
        "application_date": date.today() - timedelta(days=3),
    }
    defaults.update(kwargs)
    application = Application(user_id=user.id, company_id=company.id, job_title=job_title, status=status, **defaults)
    db.session.add(application)
    db.session.commit()
    return application


def make_reminder(user, title="Relancer", when=None, **kwargs):
    reminder = Reminder(
        user_id=user.id,
        title=title,
        reminder_type=kwargs.pop("reminder_type", "follow_up"),
        reminder_date=when or (datetime.now() + timedelta(days=1)),
        **kwargs,
    )
    db.session.add(reminder)
    db.session.commit()
    return reminder


@pytest.fixture()
def user(app):
    return make_user()


@pytest.fixture()
def other_user(app):
    return make_user(email="bob@example.com", full_name="Bob Durand")


@pytest.fixture()
def auth_client(client, user):
    response = login(client)
    assert response.status_code == 302
    return client
