from app.constants import (
    APPLICATION_STATUSES,
    CONTRACT_TYPES,
    DOMAINS,
    PRIORITIES,
    SOURCES,
    STATUS_COLORS,
    STATUS_TO_APPLY,
    WORK_MODES,
)
from app.extensions import db
from app.utils.helpers import local_now


class Application(db.Model):
    __tablename__ = "applications"
    __table_args__ = (
        db.Index("ix_applications_user_status", "user_id", "status"),
        db.Index("ix_applications_user_application_date", "user_id", "application_date"),
        {"mysql_charset": "utf8mb4", "mysql_collate": "utf8mb4_unicode_ci"},
    )

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    company_id = db.Column(
        db.Integer, db.ForeignKey("companies.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    contact_id = db.Column(db.Integer, db.ForeignKey("contacts.id", ondelete="SET NULL"), nullable=True, index=True)
    job_title = db.Column(db.String(200), nullable=False)
    domain = db.Column(db.String(40), nullable=False, default="other")
    contract_type = db.Column(db.String(40), nullable=False, default="pfe")
    description = db.Column(db.Text)
    city = db.Column(db.String(100))
    country = db.Column(db.String(100))
    work_mode = db.Column(db.String(20), nullable=False, default="onsite")
    offer_url = db.Column(db.String(500))
    source = db.Column(db.String(40), nullable=False, default="linkedin")
    publication_date = db.Column(db.Date)
    application_date = db.Column(db.Date)
    deadline = db.Column(db.Date, index=True)
    interview_date = db.Column(db.DateTime, index=True)
    follow_up_date = db.Column(db.Date, index=True)
    status = db.Column(db.String(30), nullable=False, default=STATUS_TO_APPLY, index=True)
    priority = db.Column(db.String(10), nullable=False, default="medium")
    notes = db.Column(db.Text)
    created_at = db.Column(db.DateTime, nullable=False, default=local_now)
    updated_at = db.Column(db.DateTime, nullable=False, default=local_now, onupdate=local_now)

    user = db.relationship("User", back_populates="applications")
    company = db.relationship("Company", back_populates="applications")
    contact = db.relationship("Contact", back_populates="applications")
    reminders = db.relationship("Reminder", back_populates="application", lazy="dynamic")

    def change_status(self, new_status: str) -> None:
        """Validate and apply a new status (used by quick edit and Kanban)."""
        if new_status not in APPLICATION_STATUSES:
            raise ValueError("Statut invalide.")
        if self.status == STATUS_TO_APPLY and new_status != STATUS_TO_APPLY and not self.application_date:
            self.application_date = local_now().date()
        self.status = new_status

    # --- Display helpers -------------------------------------------------------
    @property
    def status_label(self) -> str:
        return APPLICATION_STATUSES.get(self.status, self.status)

    @property
    def status_color(self) -> str:
        return STATUS_COLORS.get(self.status, "#64748B")

    @property
    def priority_label(self) -> str:
        return PRIORITIES.get(self.priority, self.priority)

    @property
    def domain_label(self) -> str:
        return DOMAINS.get(self.domain, self.domain)

    @property
    def contract_label(self) -> str:
        return CONTRACT_TYPES.get(self.contract_type, self.contract_type)

    @property
    def work_mode_label(self) -> str:
        return WORK_MODES.get(self.work_mode, self.work_mode)

    @property
    def source_label(self) -> str:
        return SOURCES.get(self.source, self.source)

    @property
    def reference_date(self):
        """Date used by statistics: application date, otherwise creation date."""
        return self.application_date or (self.created_at.date() if self.created_at else None)

    def __repr__(self) -> str:
        return f"<Application {self.job_title}>"
