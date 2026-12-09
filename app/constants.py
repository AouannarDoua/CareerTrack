"""Business constants. Keys are stored in the database, labels are shown in the UI."""

# --- Application statuses (order = Kanban column order) -----------------------
STATUS_TO_APPLY = "to_apply"
STATUS_APPLIED = "applied"
STATUS_IN_REVIEW = "in_review"
STATUS_INTERVIEW = "interview"
STATUS_TECHNICAL_TEST = "technical_test"
STATUS_ACCEPTED = "accepted"
STATUS_REJECTED = "rejected"
STATUS_NO_RESPONSE = "no_response"

APPLICATION_STATUSES = {
    STATUS_TO_APPLY: "À postuler",
    STATUS_APPLIED: "Envoyée",
    STATUS_IN_REVIEW: "En cours de traitement",
    STATUS_INTERVIEW: "Entretien",
    STATUS_TECHNICAL_TEST: "Test technique",
    STATUS_ACCEPTED: "Acceptée",
    STATUS_REJECTED: "Refusée",
    STATUS_NO_RESPONSE: "Sans réponse",
}

STATUS_COLORS = {
    STATUS_TO_APPLY: "#94A3B8",
    STATUS_APPLIED: "#4F46E5",
    STATUS_IN_REVIEW: "#818CF8",
    STATUS_INTERVIEW: "#0EA5E9",
    STATUS_TECHNICAL_TEST: "#8B5CF6",
    STATUS_ACCEPTED: "#10B981",
    STATUS_REJECTED: "#EF4444",
    STATUS_NO_RESPONSE: "#F59E0B",
}

STATUS_ICONS = {
    STATUS_TO_APPLY: "bi-bookmark",
    STATUS_APPLIED: "bi-send",
    STATUS_IN_REVIEW: "bi-hourglass-split",
    STATUS_INTERVIEW: "bi-people",
    STATUS_TECHNICAL_TEST: "bi-code-slash",
    STATUS_ACCEPTED: "bi-trophy",
    STATUS_REJECTED: "bi-x-octagon",
    STATUS_NO_RESPONSE: "bi-question-circle",
}

# Statuses meaning that the company answered (used by the response rate)
RESPONDED_STATUSES = (
    STATUS_IN_REVIEW,
    STATUS_INTERVIEW,
    STATUS_TECHNICAL_TEST,
    STATUS_ACCEPTED,
    STATUS_REJECTED,
)
# Statuses meaning that the application has been sent
SUBMITTED_STATUSES = tuple(s for s in APPLICATION_STATUSES if s != STATUS_TO_APPLY)
# Statuses still active (used by the "in progress" counter)
ACTIVE_STATUSES = (STATUS_IN_REVIEW, STATUS_INTERVIEW, STATUS_TECHNICAL_TEST)

# --- Priorities ------------------------------------------------------------------
PRIORITY_LOW = "low"
PRIORITY_MEDIUM = "medium"
PRIORITY_HIGH = "high"
PRIORITIES = {PRIORITY_LOW: "Faible", PRIORITY_MEDIUM: "Moyenne", PRIORITY_HIGH: "Haute"}
PRIORITY_ORDER = {PRIORITY_LOW: 1, PRIORITY_MEDIUM: 2, PRIORITY_HIGH: 3}

# --- Domains ---------------------------------------------------------------------
DOMAINS = {
    "ai": "Intelligence Artificielle",
    "ml": "Machine Learning",
    "dl": "Deep Learning",
    "data_science": "Data Science",
    "data_engineering": "Data Engineering",
    "genai": "Generative AI",
    "llm_rag": "LLM et RAG",
    "computer_vision": "Computer Vision",
    "nlp": "NLP",
    "mlops": "MLOps",
    "cloud": "Cloud Computing",
    "web": "Développement Web",
    "devops": "DevOps",
    "bi": "Business Intelligence",
    "other": "Autre",
}

# --- Contract types ----------------------------------------------------------------
CONTRACT_TYPES = {
    "pfe": "Stage PFE",
    "internship": "Stage",
    "cdi": "CDI",
    "cdd": "CDD",
    "apprenticeship": "Alternance",
    "freelance": "Freelance",
}

# --- Work modes --------------------------------------------------------------------
WORK_MODES = {"onsite": "Présentiel", "hybrid": "Hybride", "remote": "Télétravail"}

# --- Sources -------------------------------------------------------------------------
SOURCES = {
    "linkedin": "LinkedIn",
    "career_site": "Site carrière",
    "email": "E-mail",
    "referral": "Recommandation",
    "spontaneous": "Candidature spontanée",
    "job_fair": "Forum de recrutement",
    "other": "Autre",
}

# --- Reminders -------------------------------------------------------------------------
REMINDER_TYPES = {
    "follow_up": "Relance de candidature",
    "interview": "Entretien",
    "technical_test": "Test technique",
    "deadline": "Date limite",
    "other": "Autre",
}

# Calendar colours per event type
EVENT_COLORS = {
    "interview": "#0EA5E9",
    "technical_test": "#8B5CF6",
    "deadline": "#EF4444",
    "follow_up": "#F59E0B",
    "other": "#10B981",
}
EVENT_TYPE_LABELS = {
    "interview": "Entretien",
    "technical_test": "Test technique",
    "deadline": "Date limite",
    "follow_up": "Relance",
    "other": "Rappel personnalisé",
}

THEMES = {"light": "Clair", "dark": "Sombre"}

# Sort options for the applications list: key -> label
APPLICATION_SORTS = {
    "created_desc": "Plus récentes",
    "created_asc": "Plus anciennes",
    "application_date_desc": "Date de candidature",
    "deadline_asc": "Date limite proche",
    "priority_desc": "Priorité",
    "company_asc": "Entreprise (A-Z)",
    "title_asc": "Poste (A-Z)",
}


def choices(mapping, blank_label=None):
    """Turn a {key: label} mapping into WTForms choices."""
    items = list(mapping.items())
    if blank_label is not None:
        items.insert(0, ("", blank_label))
    return items
