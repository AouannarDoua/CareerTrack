from app.constants import EVENT_COLORS, REMINDER_TYPES
from app.extensions import db
from app.utils.helpers import local_now


class Reminder(db.Model):
    __tablename__ = "reminders"
    __table_args__ = (
        db.Index("ix_reminders_user_completed_date", "user_id", "is_completed", "reminder_date"),
        {"mysql_charset": "utf8mb4", "mysql_collate": "utf8mb4_unicode_ci"},
    )

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    application_id = db.Column(
        db.Integer, db.ForeignKey("applications.id", ondelete="SET NULL"), nullable=True, index=True
    )
    title = db.Column(db.String(200), nullable=False)
    description = db.Column(db.Text)
    reminder_type = db.Column(db.String(30), nullable=False, default="other")
    reminder_date = db.Column(db.DateTime, nullable=False, index=True)
    is_completed = db.Column(db.Boolean, nullable=False, default=False)
    created_at = db.Column(db.DateTime, nullable=False, default=local_now)
    updated_at = db.Column(db.DateTime, nullable=False, default=local_now, onupdate=local_now)

    user = db.relationship("User", back_populates="reminders")
    application = db.relationship("Application", back_populates="reminders")

    @property
    def type_label(self) -> str:
        return REMINDER_TYPES.get(self.reminder_type, self.reminder_type)

    @property
    def color(self) -> str:
        return EVENT_COLORS.get(self.reminder_type, EVENT_COLORS["other"])

    @property
    def is_overdue(self) -> bool:
        return not self.is_completed and self.reminder_date < local_now()

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "title": self.title,
            "description": self.description or "",
            "type": self.reminder_type,
            "type_label": self.type_label,
            "date": self.reminder_date.isoformat(timespec="minutes"),
            "is_completed": self.is_completed,
            "is_overdue": self.is_overdue,
            "application_id": self.application_id,
        }

    def __repr__(self) -> str:
        return f"<Reminder {self.title}>"
