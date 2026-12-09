from flask_login import current_user
from flask_wtf import FlaskForm
from wtforms import EmailField, PasswordField, RadioField, StringField, SubmitField
from wtforms.validators import DataRequired, Email, EqualTo, Length, ValidationError

from app.constants import THEMES, choices
from app.extensions import db
from app.models import User
from app.utils.validators import StrongPassword


class ProfileForm(FlaskForm):
    full_name = StringField("Nom complet", validators=[DataRequired("Le nom est obligatoire."), Length(min=2, max=120)])
    email = EmailField(
        "Adresse e-mail",
        validators=[DataRequired("L'adresse e-mail est obligatoire."), Email("Adresse e-mail invalide."), Length(max=255)],
    )
    submit_profile = SubmitField("Mettre à jour")

    def validate_email(self, field):
        field.data = field.data.strip().lower()
        other = db.session.execute(
            db.select(User.id).where(User.email == field.data, User.id != current_user.id)
        ).first()
        if other:
            raise ValidationError("Cette adresse e-mail est déjà utilisée.")


class PasswordForm(FlaskForm):
    current_password = PasswordField("Mot de passe actuel", validators=[DataRequired("Champ obligatoire.")])
    new_password = PasswordField("Nouveau mot de passe", validators=[DataRequired("Champ obligatoire."), StrongPassword()])
    confirm_password = PasswordField(
        "Confirmer le nouveau mot de passe",
        validators=[DataRequired("Champ obligatoire."), EqualTo("new_password", "Les mots de passe ne correspondent pas.")],
    )
    submit_password = SubmitField("Changer le mot de passe")

    def validate_current_password(self, field):
        if not current_user.check_password(field.data):
            raise ValidationError("Mot de passe actuel incorrect.")


class ThemeForm(FlaskForm):
    theme = RadioField("Thème", choices=choices(THEMES), validators=[DataRequired()])
    submit_theme = SubmitField("Appliquer le thème")


class DeleteAccountForm(FlaskForm):
    password = PasswordField("Mot de passe", validators=[DataRequired("Le mot de passe est obligatoire.")])
    confirmation = StringField(
        'Tapez "SUPPRIMER" pour confirmer', validators=[DataRequired("Veuillez confirmer la suppression.")]
    )
    submit_delete = SubmitField("Supprimer définitivement mon compte")

    def validate_password(self, field):
        if not current_user.check_password(field.data):
            raise ValidationError("Mot de passe incorrect.")

    def validate_confirmation(self, field):
        if field.data.strip().upper() != "SUPPRIMER":
            raise ValidationError('Veuillez taper exactement "SUPPRIMER".')
