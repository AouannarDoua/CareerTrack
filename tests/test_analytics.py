from datetime import date, timedelta

from app.services.analytics_service import compute_statistics

from .conftest import make_application, make_company, make_user


def test_statistics_with_no_data_do_not_divide_by_zero(app):
    user = make_user()
    stats = compute_statistics(user)
    assert stats["total"] == 0
    assert stats["response_rate"] == 0
    assert stats["acceptance_rate"] == 0
    assert stats["avg_per_week"] == 0


def test_statistics_only_to_apply_gives_zero_rates(app):
    user = make_user()
    make_application(user, make_company(user), status="to_apply", application_date=None)
    stats = compute_statistics(user)
    assert stats["total"] == 1 and stats["submitted"] == 0
    assert stats["response_rate"] == 0 and stats["acceptance_rate"] == 0


def test_statistics_values(app):
    user = make_user()
    company = make_company(user, "Stat Corp")
    today = date.today()
    statuses = ["to_apply", "applied", "applied", "in_review", "interview", "technical_test",
                "accepted", "rejected", "no_response", "no_response"]
    for i, status in enumerate(statuses):
        make_application(user, company, f"Job {i}", status=status, application_date=today - timedelta(days=i),
                         domain="nlp" if i % 2 else "ml", source="linkedin" if i < 5 else "referral",
                         country="France" if i < 7 else "Maroc")
    stats = compute_statistics(user)
    assert stats["total"] == 10
    assert stats["to_apply"] == 1
    assert stats["applied"] == 2
    assert stats["in_progress"] == 3        # in_review + interview + technical_test
    assert stats["accepted"] == 1
    assert stats["rejected"] == 1
    assert stats["no_response"] == 2
    assert stats["submitted"] == 9
    assert stats["responded"] == 5          # in_review, interview, technical_test, accepted, rejected
    assert stats["response_rate"] == round(5 / 9 * 100, 1)
    assert stats["acceptance_rate"] == round(1 / 9 * 100, 1)
    assert stats["interviews"] == 2         # interview + technical_test
    charts = stats["charts"]
    assert sum(charts["by_status"]["values"]) == 10
    assert dict(zip(charts["by_domain"]["labels"], charts["by_domain"]["values"])) == {"Machine Learning": 5, "NLP": 5}
    assert dict(zip(charts["by_country"]["labels"], charts["by_country"]["values"])) == {"France": 7, "Maroc": 3}
    assert charts["by_company"]["labels"] == ["Stat Corp"]
    assert charts["evolution"]["values"][-1] == 10
    assert stats["avg_per_week"] > 0


def test_statistics_period_filter_and_isolation(app):
    user = make_user()
    other = make_user(email="other@example.com")
    company = make_company(user)
    make_application(user, company, "Recent", application_date=date.today() - timedelta(days=5))
    make_application(user, company, "Old", application_date=date.today() - timedelta(days=200))
    make_application(other, make_company(other), "Other user")
    stats = compute_statistics(user, date.today() - timedelta(days=30), date.today())
    assert stats["total"] == 1
    assert compute_statistics(user)["total"] == 2


def test_stats_api_and_pages(auth_client, user):
    make_application(user, make_company(user))
    data = auth_client.get("/api/stats?period=30d").get_json()
    assert data["ok"] is True and data["stats"]["total"] == 1
    assert auth_client.get("/dashboard/").status_code == 200
    assert auth_client.get("/analytics/?period=custom&start=2026-12-31&end=2026-01-01").status_code == 200
