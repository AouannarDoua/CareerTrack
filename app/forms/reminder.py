from flask_wtf import FlaskForm
from wtforms import BooleanField, DateTimeLocalField, SelectField, StringField, SubmitField, TextAreaField
from wtforms.validators import DataRequired, Length, Optional

from app.constants import REMINDER_TYPES, choices
from app.extensions import db
from app.models import Application, Company


class ReminderForm(FlaskForm):
    title = StringField("Titre", validators=[DataRequired("Le titre est obligatoire."), Length(max=200)])
    description = TextAreaField("Description", validators=[Optional(), Length(max=5000)])
    application_id = SelectField("Candidature associée", coerce=int, validators=[Optional()])
    reminder_type = SelectField("Type de rappel", choices=choices(REMINDER_TYPES), validators=[DataRequired()])
    reminder_date = DateTimeLocalField(
        "Date et heure",
        format="%Y-%m-%dT%H:%M",
        validators=[DataRequired("La date et l'heure sont obligatoires.")],
    )
    is_completed = BooleanField("Terminé")
    submit = SubmitField("Enregistrer")

    def set_user(self, user):
        rows = db.session.execute(
            db.select(Application.id, Application.job_title, Company.name)
            .join(Company, Application.company_id == Company.id)
            .where(Application.user_id == user.id)
            .order_by(Company.name, Application.job_title)
        ).all()
        self.application_id.choices = [(0, "— Aucune candidature —")] + [
            (row[0], f"{row[2]} · {row[1]}") for row in rows
        ]
