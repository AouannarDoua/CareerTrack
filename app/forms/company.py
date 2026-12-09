from flask_wtf import FlaskForm
from wtforms import EmailField, StringField, SubmitField, TextAreaField
from wtforms.validators import DataRequired, Email, Length, Optional

from app.utils.validators import PhoneNumber, SafeURL


class CompanyForm(FlaskForm):
    name = StringField("Nom", validators=[DataRequired("Le nom est obligatoire."), Length(max=150)])
    logo_url = StringField("Logo (URL)", validators=[Optional(), Length(max=500), SafeURL()])
    sector = StringField("Secteur d'activité", validators=[Optional(), Length(max=120)])
    description = TextAreaField("Description", validators=[Optional(), Length(max=10000)])
    city = StringField("Ville", validators=[Optional(), Length(max=100)])
    country = StringField("Pays", validators=[Optional(), Length(max=100)])
    address = StringField("Adresse", validators=[Optional(), Length(max=255)])
    website = StringField("Site Web", validators=[Optional(), Length(max=500), SafeURL()])
    linkedin_url = StringField("Page LinkedIn", validators=[Optional(), Length(max=500), SafeURL()])
    email = EmailField("Adresse e-mail", validators=[Optional(), Email("Adresse e-mail invalide."), Length(max=255)])
    phone = StringField("Téléphone", validators=[Optional(), Length(max=40), PhoneNumber()])
    notes = TextAreaField("Notes personnelles", validators=[Optional(), Length(max=10000)])
    submit = SubmitField("Enregistrer")
