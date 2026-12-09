from app.extensions import db
from app.utils.helpers import initials_from, local_now


class Company(db.Model):
    __tablename__ = "companies"
    __table_args__ = (
        db.Index("ix_companies_user_name", "user_id", "name"),
        {"mysql_charset": "utf8mb4", "mysql_collate": "utf8mb4_unicode_ci"},
    )

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    name = db.Column(db.String(150), nullable=False)
    sector = db.Column(db.String(120))
    description = db.Column(db.Text)
    city = db.Column(db.String(100))
    country = db.Column(db.String(100))
    address = db.Column(db.String(255))
    website = db.Column(db.String(500))
    linkedin_url = db.Column(db.String(500))
    email = db.Column(db.String(255))
    phone = db.Column(db.String(40))
    logo_url = db.Column(db.String(500))
    notes = db.Column(db.Text)
    created_at = db.Column(db.DateTime, nullable=False, default=local_now)
    updated_at = db.Column(db.DateTime, nullable=False, default=local_now, onupdate=local_now)

    user = db.relationship("User", back_populates="companies")
    contacts = db.relationship("Contact", back_populates="company", lazy="dynamic")
    applications = db.relationship("Application", back_populates="company", lazy="dynamic")

    @property
    def initials(self) -> str:
        return initials_from(self.name)

    @property
    def can_be_deleted(self) -> bool:
        return self.applications.count() == 0 and self.contacts.count() == 0

    def __repr__(self) -> str:
        return f"<Company {self.name}>"
