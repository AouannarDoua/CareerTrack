from app.extensions import db
from app.utils.helpers import initials_from, local_now


class Contact(db.Model):
    __tablename__ = "contacts"
    __table_args__ = {"mysql_charset": "utf8mb4", "mysql_collate": "utf8mb4_unicode_ci"}

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    company_id = db.Column(
        db.Integer, db.ForeignKey("companies.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    full_name = db.Column(db.String(120), nullable=False)
    position = db.Column(db.String(120))
    email = db.Column(db.String(255))
    phone = db.Column(db.String(40))
    linkedin_url = db.Column(db.String(500))
    first_contact_date = db.Column(db.Date)
    last_contact_date = db.Column(db.Date)
    notes = db.Column(db.Text)
    created_at = db.Column(db.DateTime, nullable=False, default=local_now)
    updated_at = db.Column(db.DateTime, nullable=False, default=local_now, onupdate=local_now)

    user = db.relationship("User", back_populates="contacts")
    company = db.relationship("Company", back_populates="contacts")
    applications = db.relationship("Application", back_populates="contact", lazy="dynamic")

    @property
    def initials(self) -> str:
        return initials_from(self.full_name)

    def to_dict(self) -> dict:
        return {"id": self.id, "full_name": self.full_name, "position": self.position or ""}

    def __repr__(self) -> str:
        return f"<Contact {self.full_name}>"
