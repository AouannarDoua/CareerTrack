"""Custom WTForms validators."""
import re
from urllib.parse import urlparse

from wtforms.validators import ValidationError

PHONE_RE = re.compile(r"^[0-9+()./\-\s]{6,30}$")


class SafeURL:
    """Accept only absolute http(s) URLs (blocks ``javascript:`` and similar)."""

    def __init__(self, message=None):
        self.message = message or "Veuillez saisir une URL valide commençant par http:// ou https://."

    def __call__(self, form, field):
        value = (field.data or "").strip()
        if not value:
            return
        parsed = urlparse(value)
        if parsed.scheme not in ("http", "https") or not parsed.netloc or " " in value:
            raise ValidationError(self.message)
        field.data = value


class StrongPassword:
    """At least 8 characters, one letter and one digit."""

    def __init__(self, message=None):
        self.message = message or (
            "Le mot de passe doit contenir au moins 8 caractères, dont une lettre et un chiffre."
        )

    def __call__(self, form, field):
        value = field.data or ""
        if len(value) < 8 or not re.search(r"[A-Za-z]", value) or not re.search(r"\d", value):
            raise ValidationError(self.message)


class PhoneNumber:
    def __init__(self, message=None):
        self.message = message or "Numéro de téléphone invalide."

    def __call__(self, form, field):
        value = (field.data or "").strip()
        if value and not PHONE_RE.match(value):
            raise ValidationError(self.message)


class DateAfter:
    """Ensure this date field is not earlier than another date field."""

    def __init__(self, other_field: str, message: str):
        self.other_field = other_field
        self.message = message

    def __call__(self, form, field):
        other = form[self.other_field].data
        if field.data and other and field.data < other:
            raise ValidationError(self.message)
