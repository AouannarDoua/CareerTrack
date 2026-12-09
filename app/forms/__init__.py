"""Flask-WTF forms (server-side validation + CSRF tokens)."""
from .auth import LoginForm, RegisterForm
from .application import ApplicationForm
from .company import CompanyForm
from .contact import ContactForm
from .reminder import ReminderForm
from .profile import DeleteAccountForm, PasswordForm, ProfileForm, ThemeForm

__all__ = [
    "LoginForm",
    "RegisterForm",
    "ApplicationForm",
    "CompanyForm",
    "ContactForm",
    "ReminderForm",
    "ProfileForm",
    "PasswordForm",
    "ThemeForm",
    "DeleteAccountForm",
]
