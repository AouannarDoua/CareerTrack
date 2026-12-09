from flask_wtf import FlaskForm
from wtforms import BooleanField, EmailField, PasswordField, StringField, SubmitField
from wtforms.validators import DataRequired, Email, EqualTo, Length, ValidationError

from app.extensions import db
from app.models import User
from app.utils.validators import StrongPassword


class RegisterForm(FlaskForm):
    full_name = StringField(
        "Nom complet",
        validators=[DataRequired("Le nom complet est obligatoire."), Length(min=2, max=120)],
    )
    email = EmailField(
        "Adresse e-mail",
        validators=[
            DataRequired("L'adresse e-mail est obligatoire."),
            Email("Adresse e-mail invalide."),
            Length(max=255),
        ],
    )
    password = PasswordField(
        "Mot de passe", validators=[DataRequired("Le mot de passe est obligatoire."), StrongPassword()]
    )
    confirm_password = PasswordField(
        "Confirmation du mot de passe",
        validators=[
            DataRequired("Veuillez confirmer le mot de passe."),
            EqualTo("password", "Les mots de passe ne correspondent pas."),
        ],
    )
    submit = SubmitField("Créer mon compte")

    def validate_email(self, field):
        field.data = field.data.strip().lower()
        exists = db.session.execute(db.select(User.id).filter_by(email=field.data)).first()
        if exists:
            raise ValidationError("Un compte existe déjà avec cette adresse e-mail.")

    def validate_full_name(self, field):
        field.data = " ".join(field.data.split())


class LoginForm(FlaskForm):
    email = EmailField(
        "Adresse e-mail",
        validators=[DataRequired("L'adresse e-mail est obligatoire."), Email("Adresse e-mail invalide.")],
    )
    password = PasswordField("Mot de passe", validators=[DataRequired("Le mot de passe est obligatoire.")])
    remember = BooleanField("Se souvenir de moi")
    submit = SubmitField("Se connecter")
