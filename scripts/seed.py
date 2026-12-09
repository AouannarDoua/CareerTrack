"""Populate CareerTrack with fictitious demonstration data.

Usage (from the project root, virtual environment activated):

    python scripts/seed.py            # create the demo account and its data (idempotent)
    python scripts/seed.py --reset    # delete the demo account's data and recreate it

Demo account:  demo@example.com  /  Demo1234!

All companies, people, e-mails and phone numbers are invented. Running the
script several times never creates duplicates: every record is looked up by
a natural key (name, e-mail, title...) before being created.
"""
import argparse
import os
import sys
from datetime import datetime, time, timedelta

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, PROJECT_ROOT)

from sqlalchemy import inspect  # noqa: E402
from werkzeug.security import generate_password_hash  # noqa: E402

from app import create_app  # noqa: E402
from app.extensions import db  # noqa: E402
from app.models import Application, Company, Contact, Reminder, User  # noqa: E402
from app.utils.helpers import local_today  # noqa: E402

DEMO_EMAIL = "demo@example.com"
DEMO_PASSWORD = "Demo1234!"
DEMO_NAME = "Yasmine Demo"

COMPANIES = [
    # name, sector, city, country, website
    ("Nimbus Analytics", "Conseil en data", "Paris", "France", "https://nimbus-analytics.example"),
    ("Quantix Labs", "Intelligence artificielle", "Lyon", "France", "https://quantix-labs.example"),
    ("Orion Data Systems", "Éditeur de logiciels", "Casablanca", "Maroc", "https://orion-data.example"),
    ("Lumen AI", "Startup IA générative", "Montréal", "Canada", "https://lumen-ai.example"),
    ("Atlas Cloud Services", "Cloud et infrastructure", "Bruxelles", "Belgique", "https://atlas-cloud.example"),
    ("Helix Vision", "Vision par ordinateur", "Grenoble", "France", "https://helix-vision.example"),
    ("Verbatim NLP", "Traitement du langage", "Genève", "Suisse", "https://verbatim-nlp.example"),
    ("Polaris BI", "Business Intelligence", "Rabat", "Maroc", "https://polaris-bi.example"),
    ("Cobalt DevOps", "Services DevOps", "Berlin", "Allemagne", "https://cobalt-devops.example"),
    ("Sigma Retail Tech", "Retail et e-commerce", "Lille", "France", "https://sigma-retail.example"),
]

CONTACTS = [
    # full_name, company, position
    ("Claire Fontaine", "Nimbus Analytics", "Talent Acquisition Manager"),
    ("Hugo Marchal", "Nimbus Analytics", "Lead Data Scientist"),
    ("Inès Bouchard", "Quantix Labs", "Responsable RH"),
    ("Karim Lahlou", "Orion Data Systems", "Directeur technique"),
    ("Salma Benali", "Orion Data Systems", "Chargée de recrutement"),
    ("Thomas Girard", "Lumen AI", "ML Engineer"),
    ("Émilie Roy", "Lumen AI", "Recruteuse technique"),
    ("Lucas Peeters", "Atlas Cloud Services", "Cloud Architect"),
    ("Nora Haddad", "Helix Vision", "Head of Computer Vision"),
    ("Julien Moreau", "Helix Vision", "Chargé RH"),
    ("Léa Vogel", "Verbatim NLP", "NLP Research Lead"),
    ("Youssef Amrani", "Polaris BI", "Manager BI"),
    ("Anna Keller", "Cobalt DevOps", "Engineering Manager"),
    ("Mehdi Tazi", "Sigma Retail Tech", "Data Manager"),
    ("Sophie Lemaire", "Quantix Labs", "CTO"),
]

# job_title, company, domain, contract, status, priority, source, work_mode, days_ago (application), extra
APPLICATIONS = [
    ("Stage PFE — Data Scientist NLP", "Verbatim NLP", "nlp", "pfe", "interview", "high", "linkedin", "hybrid", 18, {"interview_in": 3}),
    ("Stage PFE — Ingénieur LLM & RAG", "Lumen AI", "llm_rag", "pfe", "technical_test", "high", "career_site", "remote", 12, {"interview_in": 5}),
    ("Stage PFE — Computer Vision", "Helix Vision", "computer_vision", "pfe", "in_review", "high", "job_fair", "onsite", 9, {"follow_up_in": 2}),
    ("Stagiaire Machine Learning", "Quantix Labs", "ml", "internship", "applied", "medium", "linkedin", "hybrid", 6, {"follow_up_in": 4}),
    ("Stage PFE — MLOps Engineer", "Atlas Cloud Services", "mlops", "pfe", "applied", "medium", "career_site", "hybrid", 4, {"follow_up_in": 7}),
    ("Data Engineer Junior", "Nimbus Analytics", "data_engineering", "cdi", "to_apply", "high", "linkedin", "onsite", None, {"deadline_in": 4}),
    ("Stage PFE — Generative AI", "Lumen AI", "genai", "pfe", "to_apply", "high", "referral", "remote", None, {"deadline_in": 9}),
    ("Analyste BI (Alternance)", "Polaris BI", "bi", "apprenticeship", "to_apply", "medium", "email", "onsite", None, {"deadline_in": 15}),
    ("Stage — Développeur Web Full Stack", "Sigma Retail Tech", "web", "internship", "to_apply", "low", "career_site", "hybrid", None, {"deadline_in": 2}),
    ("Stage PFE — Deep Learning", "Helix Vision", "dl", "pfe", "accepted", "high", "spontaneous", "onsite", 75, {"interview_ago": 50}),
    ("Data Scientist Junior", "Nimbus Analytics", "data_science", "cdi", "rejected", "medium", "linkedin", "hybrid", 95, {"interview_ago": 70}),
    ("Stage — Ingénieur DevOps", "Cobalt DevOps", "devops", "internship", "rejected", "low", "linkedin", "remote", 110, {}),
    ("Stage PFE — Data Engineering", "Orion Data Systems", "data_engineering", "pfe", "no_response", "medium", "job_fair", "onsite", 60, {"follow_up_ago": 20}),
    ("Ingénieur IA (CDD)", "Quantix Labs", "ai", "cdd", "no_response", "medium", "email", "hybrid", 48, {"follow_up_ago": 10}),
    ("Stage PFE — Cloud Computing", "Atlas Cloud Services", "cloud", "pfe", "interview", "medium", "referral", "hybrid", 25, {"interview_in": 10}),
    ("Consultant Data Freelance", "Polaris BI", "data_science", "freelance", "in_review", "low", "linkedin", "remote", 15, {"follow_up_in": 1}),
    ("Stage — NLP Research", "Verbatim NLP", "nlp", "internship", "accepted", "medium", "career_site", "onsite", 130, {"interview_ago": 110}),
    ("Stage PFE — Business Intelligence", "Polaris BI", "bi", "pfe", "applied", "medium", "career_site", "onsite", 2, {"follow_up_in": 12}),
    ("Stage — Data Analyst", "Sigma Retail Tech", "data_science", "internship", "rejected", "low", "linkedin", "hybrid", 140, {}),
    ("Stage PFE — Machine Learning", "Orion Data Systems", "ml", "pfe", "in_review", "high", "linkedin", "hybrid", 20, {"follow_up_in": 3}),
    ("Ingénieur Computer Vision Junior", "Helix Vision", "computer_vision", "cdi", "applied", "medium", "career_site", "onsite", 33, {"follow_up_ago": 3}),
    ("Stage — Développeur Web", "Cobalt DevOps", "web", "internship", "no_response", "low", "spontaneous", "remote", 85, {}),
    ("Stage PFE — IA Générative & Agents", "Quantix Labs", "genai", "pfe", "technical_test", "high", "linkedin", "hybrid", 10, {"interview_in": 1}),
    ("Alternance Data Engineer", "Nimbus Analytics", "data_engineering", "apprenticeship", "applied", "medium", "job_fair", "hybrid", 40, {}),
    ("Stage PFE — Intelligence Artificielle", "Sigma Retail Tech", "other", "pfe", "to_apply", "low", "other", "onsite", None, {"deadline_in": 20}),
]

REMINDERS = [
    # title, type, offset_days, hour, completed, application title (optional)
    ("Relancer Quantix Labs par e-mail", "follow_up", -2, 10, False, "Stagiaire Machine Learning"),
    ("Relancer Orion Data Systems", "follow_up", -1, 14, False, "Stage PFE — Data Engineering"),
    ("Préparer l'entretien Verbatim NLP", "interview", 0, 18, False, "Stage PFE — Data Scientist NLP"),
    ("Réviser les bases du RAG", "technical_test", 0, 20, False, "Stage PFE — Ingénieur LLM & RAG"),
    ("Envoyer la candidature Nimbus", "deadline", 2, 9, False, "Data Engineer Junior"),
    ("Relancer Helix Vision", "follow_up", 2, 11, False, "Stage PFE — Computer Vision"),
    ("Mettre à jour le CV et le portfolio GitHub", "other", 4, 19, False, None),
    ("Forum de recrutement : préparer le pitch", "other", 8, 9, False, None),
    ("Remercier l'équipe Helix Vision", "other", -40, 10, True, "Stage PFE — Deep Learning"),
    ("Relancer Polaris BI", "follow_up", -15, 9, True, "Consultant Data Freelance"),
]


def get_or_create(model, defaults=None, **keys):
    instance = db.session.execute(db.select(model).filter_by(**keys)).scalar_one_or_none()
    if instance:
        return instance, False
    instance = model(**keys, **(defaults or {}))
    db.session.add(instance)
    db.session.flush()
    return instance, True


def slug(text):
    return "".join(ch for ch in text.lower().replace(" ", ".") if ch.isalnum() or ch == ".")


def reset_demo_data(user):
    for model in (Reminder, Application, Contact, Company):
        db.session.execute(db.delete(model).where(model.user_id == user.id))
    db.session.commit()


def seed(reset=False):
    today = local_today()
    counters = {"companies": 0, "contacts": 0, "applications": 0, "reminders": 0}

    user, created = get_or_create(
        User,
        email=DEMO_EMAIL,
        defaults={"full_name": DEMO_NAME, "theme": "light", "password_hash": generate_password_hash(DEMO_PASSWORD)},
    )
    if not created and reset:
        reset_demo_data(user)

    companies = {}
    for name, sector, city, country, website in COMPANIES:
        company, new = get_or_create(
            Company,
            user_id=user.id,
            name=name,
            defaults={
                "sector": sector,
                "city": city,
                "country": country,
                "website": website,
                "linkedin_url": f"https://www.linkedin.com/company/{slug(name).replace('.', '-')}",
                "email": f"recrutement@{website.split('//')[1]}",
                "phone": "+00 0 00 00 00 00",
                "address": f"{len(name) * 3} avenue de l'Innovation, {city}",
                "description": f"{name} est une entreprise fictive du secteur « {sector} » créée pour la démonstration de CareerTrack.",
            },
        )
        companies[name] = company
        counters["companies"] += new

    contacts = {}
    for index, (full_name, company_name, position) in enumerate(CONTACTS):
        company = companies[company_name]
        email = f"{slug(full_name)}@{company.website.split('//')[1]}"
        contact, new = get_or_create(
            Contact,
            user_id=user.id,
            email=email,
            defaults={
                "full_name": full_name,
                "company_id": company.id,
                "position": position,
                "phone": f"+00 6 00 00 {index:02d} {index * 3:02d}",
                "linkedin_url": f"https://www.linkedin.com/in/{slug(full_name).replace('.', '-')}-demo",
                "first_contact_date": today - timedelta(days=90 - index * 4),
                "last_contact_date": today - timedelta(days=10 + index),
                "notes": "Contact fictif généré pour la démonstration.",
            },
        )
        contacts.setdefault(company_name, []).append(contact)
        counters["contacts"] += new

    applications = {}
    for title, company_name, domain, contract, status, priority, source, mode, days_ago, extra in APPLICATIONS:
        company = companies[company_name]
        application_date = today - timedelta(days=days_ago) if days_ago is not None else None
        interview_date = None
        if "interview_in" in extra:
            interview_date = datetime.combine(today + timedelta(days=extra["interview_in"]), time(10 if extra["interview_in"] % 2 else 14, 30))
        elif "interview_ago" in extra:
            interview_date = datetime.combine(today - timedelta(days=extra["interview_ago"]), time(11, 0))
        follow_up = None
        if "follow_up_in" in extra:
            follow_up = today + timedelta(days=extra["follow_up_in"])
        elif "follow_up_ago" in extra:
            follow_up = today - timedelta(days=extra["follow_up_ago"])
        deadline = today + timedelta(days=extra["deadline_in"]) if "deadline_in" in extra else None
        if deadline is None and application_date:
            deadline = application_date + timedelta(days=21)
        publication = (application_date or today) - timedelta(days=7)
        contact_list = contacts.get(company_name) or []

        application, new = get_or_create(
            Application,
            user_id=user.id,
            company_id=company.id,
            job_title=title,
            defaults={
                "contact_id": contact_list[0].id if contact_list else None,
                "domain": domain,
                "contract_type": contract,
                "status": status,
                "priority": priority,
                "source": source,
                "work_mode": mode,
                "city": company.city,
                "country": company.country,
                "offer_url": f"{company.website}/carrieres/{slug(title).replace('.', '-')[:60]}",
                "description": (
                    "Missions : participer à la conception de modèles, analyser les données, "
                    "industrialiser les pipelines et présenter les résultats.\n"
                    "Profil : étudiant(e) en école d'ingénieurs ou master, curieux(se) et autonome."
                ),
                "publication_date": publication,
                "application_date": application_date,
                "deadline": deadline,
                "interview_date": interview_date,
                "follow_up_date": follow_up,
                "notes": "Candidature fictive de démonstration.",
            },
        )
        if new and application_date:
            # Spread creation dates so that monthly charts are meaningful
            application.created_at = datetime.combine(application_date, time(9, 0))
        applications[title] = application
        counters["applications"] += new

    for title, kind, offset, hour, completed, app_title in REMINDERS:
        app_ = applications.get(app_title) if app_title else None
        _, new = get_or_create(
            Reminder,
            user_id=user.id,
            title=title,
            defaults={
                "reminder_type": kind,
                "reminder_date": datetime.combine(today + timedelta(days=offset), time(hour, 0)),
                "is_completed": completed,
                "application_id": app_.id if app_ else None,
                "description": "Rappel de démonstration.",
            },
        )
        counters["reminders"] += new

    db.session.commit()
    return user, counters


def main():
    parser = argparse.ArgumentParser(description="Génère les données de démonstration CareerTrack.")
    parser.add_argument("--reset", action="store_true", help="Supprime puis recrée les données du compte de démonstration.")
    args = parser.parse_args()

    app = create_app(os.environ.get("FLASK_CONFIG", "development"))
    with app.app_context():
        required = {"users", "companies", "contacts", "applications", "reminders"}
        existing = set(inspect(db.engine).get_table_names())
        if not required.issubset(existing):
            print("Les tables n'existent pas encore. Exécutez d'abord : flask db upgrade")
            sys.exit(1)
        user, counters = seed(reset=args.reset)
        print("Données de démonstration prêtes.")
        print(f"  Compte      : {DEMO_EMAIL}")
        print(f"  Mot de passe: {DEMO_PASSWORD}")
        print("  Créés       : " + ", ".join(f"{k} = {v}" for k, v in counters.items()))
        if not any(counters.values()):
            print("  (Aucun doublon créé : les données existaient déjà. Utilisez --reset pour les régénérer.)")


if __name__ == "__main__":
    main()
