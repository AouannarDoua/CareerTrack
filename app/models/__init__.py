"""SQLAlchemy models and cross-model integrity rules."""
from sqlalchemy import event
from sqlalchemy.orm import Session

from .user import User
from .company import Company
from .contact import Contact
from .application import Application
from .reminder import Reminder

__all__ = ["User", "Company", "Contact", "Application", "Reminder"]


class OwnershipError(ValueError):
    """Raised when related records do not belong to the same user."""


@event.listens_for(Session, "before_flush")
def enforce_same_owner(session, flush_context, instances):
    """Guarantee that every related record belongs to the same user.

    This is a last line of defence: forms and routes already restrict the
    choices to the current user's data.
    """
    for obj in list(session.new) + list(session.dirty):
        if isinstance(obj, Contact):
            company = session.get(Company, obj.company_id) if obj.company_id else obj.company
            if company is not None and company.user_id != obj.user_id:
                raise OwnershipError("Le contact et l'entreprise doivent appartenir au même utilisateur.")
        elif isinstance(obj, Application):
            company = session.get(Company, obj.company_id) if obj.company_id else obj.company
            if company is not None and company.user_id != obj.user_id:
                raise OwnershipError("La candidature et l'entreprise doivent appartenir au même utilisateur.")
            contact = session.get(Contact, obj.contact_id) if obj.contact_id else obj.contact
            if contact is not None and contact.user_id != obj.user_id:
                raise OwnershipError("La candidature et le contact doivent appartenir au même utilisateur.")
        elif isinstance(obj, Reminder):
            application = session.get(Application, obj.application_id) if obj.application_id else obj.application
            if application is not None and application.user_id != obj.user_id:
                raise OwnershipError("Le rappel et la candidature doivent appartenir au même utilisateur.")
