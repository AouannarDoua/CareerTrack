from flask_wtf import FlaskForm
from wtforms import DateField, EmailField, SelectField, StringField, SubmitField, TextAreaField
from wtforms.validators import DataRequired, Email, Length, Optional, ValidationError

from app.extensions import db
from app.models import Company
from app.utils.validators import DateAfter, PhoneNumber, SafeURL


class ContactForm(FlaskForm):
    full_name = StringField("Nom complet", validators=[DataRequired("Le nom est obligatoire."), Length(max=120)])
    company_id = SelectField("Entreprise", coerce=int, validators=[DataRequired("Veuillez choisir une entreprise.")])
    position = StringField("Poste occupé", validators=[Optional(), Length(max=120)])
    email = EmailField("Adresse e-mail", validators=[Optional(), Email("Adresse e-mail invalide."), Length(max=255)])
    phone = StringField("Téléphone", validators=[Optional(), Length(max=40), PhoneNumber()])
    linkedin_url = StringField("Profil LinkedIn", validators=[Optional(), Length(max=500), SafeURL()])
    first_contact_date = DateField("Date du premier contact", validators=[Optional()])
    last_contact_date = DateField(
        "Date du dernier contact",
        validators=[
            Optional(),
            DateAfter("first_contact_date", "Le dernier contact ne peut pas précéder le premier contact."),
        ],
    )
    notes = TextAreaField("Notes personnelles", validators=[Optional(), Length(max=10000)])
    submit = SubmitField("Enregistrer")

    def set_user(self, user):
        companies = db.session.execute(
            db.select(Company).filter_by(user_id=user.id).order_by(Company.name)
        ).scalars()
        self.company_id.choices = [(0, "— Choisir une entreprise —")] + [(c.id, c.name) for c in companies]

    def validate_company_id(self, field):
        if not field.data:
            raise ValidationError("Veuillez choisir une entreprise.")
