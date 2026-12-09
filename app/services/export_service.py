"""CSV and Excel exports of applications, protected against formula injection."""
import csv
import io
from datetime import date, datetime

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

from app.extensions import db
from app.models import Application

# Characters that make spreadsheet software interpret a cell as a formula
FORMULA_PREFIXES = ("=", "+", "-", "@", "\t", "\r", "\n", "|", "%")

EXPORT_COLUMNS = [
    ("Intitulé du poste", lambda a: a.job_title),
    ("Entreprise", lambda a: a.company.name if a.company else ""),
    ("Contact", lambda a: a.contact.full_name if a.contact else ""),
    ("Domaine", lambda a: a.domain_label),
    ("Type de contrat", lambda a: a.contract_label),
    ("Ville", lambda a: a.city),
    ("Pays", lambda a: a.country),
    ("Mode de travail", lambda a: a.work_mode_label),
    ("Source", lambda a: a.source_label),
    ("Lien de l'offre", lambda a: a.offer_url),
    ("Date de publication", lambda a: a.publication_date),
    ("Date de candidature", lambda a: a.application_date),
    ("Date limite", lambda a: a.deadline),
    ("Date d'entretien", lambda a: a.interview_date),
    ("Date de relance", lambda a: a.follow_up_date),
    ("Statut", lambda a: a.status_label),
    ("Priorité", lambda a: a.priority_label),
    ("Notes", lambda a: a.notes),
    ("Créée le", lambda a: a.created_at),
    ("Modifiée le", lambda a: a.updated_at),
]


def sanitize_cell(value):
    """Neutralise values that would be executed as formulas (CSV/Excel injection)."""
    if value is None:
        return ""
    if isinstance(value, (date, datetime, int, float)):
        return value
    text = str(value)
    if text.startswith(FORMULA_PREFIXES):
        return "'" + text
    return text


def _format_for_csv(value):
    if isinstance(value, datetime):
        return value.strftime("%Y-%m-%d %H:%M")
    if isinstance(value, date):
        return value.isoformat()
    return value


def get_export_rows(user):
    applications = db.session.execute(
        db.select(Application)
        .filter_by(user_id=user.id)
        .options(db.joinedload(Application.company), db.joinedload(Application.contact))
        .order_by(Application.created_at.desc())
    ).scalars().all()
    return [[sanitize_cell(getter(a)) for _, getter in EXPORT_COLUMNS] for a in applications]


def export_csv(user) -> bytes:
    """UTF-8 CSV with BOM and ';' separator (opens correctly in French Excel)."""
    buffer = io.StringIO()
    writer = csv.writer(buffer, delimiter=";", quoting=csv.QUOTE_MINIMAL)
    writer.writerow([title for title, _ in EXPORT_COLUMNS])
    for row in get_export_rows(user):
        writer.writerow([_format_for_csv(v) for v in row])
    return ("﻿" + buffer.getvalue()).encode("utf-8")


def export_xlsx(user) -> bytes:
    workbook = Workbook()
    sheet = workbook.active
    sheet.title = "Candidatures"
    headers = [title for title, _ in EXPORT_COLUMNS]
    sheet.append(headers)

    header_fill = PatternFill("solid", fgColor="4F46E5")
    for cell in sheet[1]:
        cell.font = Font(bold=True, color="FFFFFF")
        cell.fill = header_fill
        cell.alignment = Alignment(vertical="center")

    for row in get_export_rows(user):
        sheet.append(row)
        for cell in sheet[sheet.max_row]:
            # Strings are stored as plain text, never as formulas
            if isinstance(cell.value, str):
                cell.data_type = "s"
            elif isinstance(cell.value, datetime):
                cell.number_format = "dd/mm/yyyy hh:mm"
            elif isinstance(cell.value, date):
                cell.number_format = "dd/mm/yyyy"

    for index, title in enumerate(headers, start=1):
        sheet.column_dimensions[get_column_letter(index)].width = max(14, min(40, len(title) + 6))
    sheet.freeze_panes = "A2"
    sheet.auto_filter.ref = sheet.dimensions

    output = io.BytesIO()
    workbook.save(output)
    return output.getvalue()
