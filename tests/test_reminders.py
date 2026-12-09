from datetime import date, datetime, timedelta

from app.extensions import db
from app.models import Reminder
from app.services.notification_service import categorize_reminders, get_notifications

from .conftest import make_application, make_company, make_reminder


def test_create_reminder(auth_client, user):
    application = make_application(user, make_company(user))
    response = auth_client.post(
        "/reminders/new",
        data={"title": "Relancer RH", "reminder_type": "follow_up", "reminder_date": "2026-03-01T09:30",
              "application_id": str(application.id), "description": "Par e-mail"},
    )
    assert response.status_code == 302
    reminder = db.session.execute(db.select(Reminder)).scalar_one()
    assert reminder.application_id == application.id
    assert reminder.reminder_date == datetime(2026, 3, 1, 9, 30)
    assert reminder.is_completed is False


def test_reminder_validation(auth_client):
    response = auth_client.post("/reminders/new", data={"title": "", "reminder_type": "other", "reminder_date": ""})
    body = response.get_data(as_text=True)
    assert "Le titre est obligatoire" in body
    assert db.session.scalar(db.select(db.func.count(Reminder.id))) == 0


def test_edit_toggle_delete_reminder(auth_client, user):
    reminder = make_reminder(user)
    response = auth_client.post(
        f"/reminders/{reminder.id}/edit",
        data={"title": "Modifié", "reminder_type": "interview", "reminder_date": "2026-04-02T15:00", "application_id": "0"},
    )
    assert response.status_code == 302
    db.session.refresh(reminder)
    assert reminder.title == "Modifié" and reminder.reminder_type == "interview"

    auth_client.post(f"/reminders/{reminder.id}/toggle")
    db.session.refresh(reminder)
    assert reminder.is_completed is True

    assert auth_client.post(f"/reminders/{reminder.id}/delete").status_code == 302
    assert db.session.get(Reminder, reminder.id) is None


def test_complete_reminder_api(auth_client, user):
    reminder = make_reminder(user)
    response = auth_client.post(f"/api/reminders/{reminder.id}/complete", json={"completed": True})
    assert response.status_code == 200
    assert response.get_json()["reminder"]["is_completed"] is True
    response = auth_client.post(f"/api/reminders/{reminder.id}/complete", json={})
    assert response.get_json()["reminder"]["is_completed"] is False


def test_create_reminder_from_calendar_api(auth_client, user):
    response = auth_client.post(
        "/api/reminders",
        json={"title": "Préparer entretien", "reminder_type": "interview", "reminder_date": "2026-05-10T10:00",
              "application_id": "0", "description": ""},
    )
    assert response.status_code == 201
    assert response.get_json()["reminder"]["title"] == "Préparer entretien"
    bad = auth_client.post("/api/reminders", json={"title": "", "reminder_type": "other", "reminder_date": ""})
    assert bad.status_code == 422
    assert "title" in bad.get_json()["errors"]


def test_reminder_categories_and_notifications(app, user):
    now = datetime.now()
    make_reminder(user, "En retard", now - timedelta(days=2))
    make_reminder(user, "Plus tard aujourd'hui", now.replace(hour=23, minute=59, second=0, microsecond=0))
    make_reminder(user, "Demain", now + timedelta(days=1))
    make_reminder(user, "Dans 10 jours", now + timedelta(days=10))
    make_reminder(user, "Fait", now - timedelta(days=1), is_completed=True)

    groups = categorize_reminders(user)
    assert [r.title for r in groups["overdue"]] == ["En retard"]
    assert [r.title for r in groups["completed"]] == ["Fait"]
    assert {r.title for r in groups["upcoming"]} >= {"Demain", "Dans 10 jours"}
    if now.hour < 23 or now.minute < 59:
        assert [r.title for r in groups["today"]] == ["Plus tard aujourd'hui"]

    notifications = get_notifications(user)
    titles = {item["title"] for item in notifications["items"]}
    assert "En retard" in titles and "Demain" in titles
    assert "Dans 10 jours" not in titles and "Fait" not in titles
    assert notifications["overdue"] == 1


def test_notifications_api_and_reminders_page(auth_client, user):
    make_reminder(user, "Urgent", datetime.now() - timedelta(hours=1))
    data = auth_client.get("/api/notifications").get_json()
    assert data["count"] == 1 and data["items"][0]["is_overdue"] is True
    assert "Urgent" in auth_client.get("/reminders/?tab=overdue").get_data(as_text=True)


def test_calendar_events_api(auth_client, user):
    today = date.today()
    company = make_company(user, "Calendrier SA")
    make_application(
        user, company, "Stage CV", status="interview",
        interview_date=datetime.combine(today + timedelta(days=2), datetime.min.time()).replace(hour=10),
        deadline=today + timedelta(days=5), follow_up_date=today + timedelta(days=3),
    )
    make_reminder(user, "Rappel perso", datetime.combine(today + timedelta(days=1), datetime.min.time()).replace(hour=9),
                  reminder_type="other")
    start, end = (today - timedelta(days=7)).isoformat(), (today + timedelta(days=30)).isoformat()
    events = auth_client.get(f"/api/calendar/events?start={start}&end={end}").get_json()
    types = sorted(e["extendedProps"]["type"] for e in events)
    assert types == ["deadline", "follow_up", "interview", "other"]
    assert all(e["backgroundColor"] for e in events)
    assert auth_client.get("/calendar/").status_code == 200
