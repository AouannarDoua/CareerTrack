from flask_wtf import FlaskForm
from wtforms import DateField, DateTimeLocalField, SelectField, StringField, SubmitField, TextAreaField
from wtforms.validators import DataRequired, Length, Optional, ValidationError

from app.constants import (
    APPLICATION_STATUSES,
    CONTRACT_TYPES,
    DOMAINS,
    PRIORITIES,
    SOURCES,
    WORK_MODES,
    choices,
)
from app.extensions import db
from app.models import Company, Contact
from app.utils.validators import DateAfter, SafeURL


class ApplicationForm(FlaskForm):
    job_title = StringField(
        "Intitulé du poste", validators=[DataRequired("L'intitulé du poste est obligatoire."), Length(max=200)]
    )
    company_id = SelectField(
        "Entreprise", coerce=int, validators=[DataRequired("Veuillez choisir une entreprise.")]
    )
    contact_id = SelectField("Contact associé", coerce=int, validators=[Optional()])
    domain = SelectField("Domaine", choices=choices(DOMAINS), validators=[DataRequired()])
    contract_type = SelectField("Type de contrat", choices=choices(CONTRACT_TYPES), validators=[DataRequired()])
    description = TextAreaField("Description de l'offre", validators=[Optional(), Length(max=10000)])
    city = StringField("Ville", validators=[Optional(), Length(max=100)])
    country = StringField("Pays", validators=[Optional(), Length(max=100)])
    work_mode = SelectField("Mode de travail", choices=choices(WORK_MODES), validators=[DataRequired()])
    offer_url = StringField("Lien de l'offre", validators=[Optional(), Length(max=500), SafeURL()])
    source = SelectField("Source de l'offre", choices=choices(SOURCES), validators=[DataRequired()])
    publication_date = DateField("Date de publication", validators=[Optional()])
    application_date = DateField(
        "Date de candidature",
        validators=[
            Optional(),
            DateAfter("publication_date", "La date de candidature ne peut pas précéder la publication."),
        ],
    )
    deadline = DateField("Date limite", validators=[Optional()])
    interview_date = DateTimeLocalField("Date d'entretien", format="%Y-%m-%dT%H:%M", validators=[Optional()])
    follow_up_date = DateField("Date de relance", validators=[Optional()])
    status = SelectField("Statut", choices=choices(APPLICATION_STATUSES), validators=[DataRequired()])
    priority = SelectField("Priorité", choices=choices(PRIORITIES), default="medium", validators=[DataRequired()])
    notes = TextAreaField("Notes personnelles", validators=[Optional(), Length(max=10000)])
    submit = SubmitField("Enregistrer")

    def set_user(self, user):
        """Restrict company and contact choices to the current user's data."""
        self._user = user
        companies = db.session.execute(
            db.select(Company).filter_by(user_id=user.id).order_by(Company.name)
        ).scalars()
        self.company_id.choices = [(0, "— Choisir une entreprise —")] + [(c.id, c.name) for c in companies]
        contacts = db.session.execute(
            db.select(Contact).filter_by(user_id=user.id).order_by(Contact.full_name)
        ).scalars()
        self.contact_id.choices = [(0, "— Aucun contact —")] + [
            (c.id, f"{c.full_name} ({c.company.name})") for c in contacts
        ]
        rows = db.session.execute(
            db.select(Contact.id, Contact.company_id).filter_by(user_id=user.id)
        ).all()
        self._contacts_company = {row[0]: row[1] for row in rows}

    def validate_company_id(self, field):
        if not field.data:
            raise ValidationError("Veuillez choisir une entreprise.")

    def validate_contact_id(self, field):
        if field.data and self._contacts_company.get(field.data) != self.company_id.data:
            raise ValidationError("Ce contact n'appartient pas à l'entreprise sélectionnée.")
