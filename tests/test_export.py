import io

from openpyxl import load_workbook

from app.services.export_service import sanitize_cell

from .conftest import make_application, make_company


def test_sanitize_cell_neutralises_formulas():
    assert sanitize_cell("=HYPERLINK(\"http://x\")") == "'=HYPERLINK(\"http://x\")"
    assert sanitize_cell("+33 1 00") == "'+33 1 00"
    assert sanitize_cell("-2+3") == "'-2+3"
    assert sanitize_cell("@SUM(A1)") == "'@SUM(A1)"
    assert sanitize_cell("Normal text") == "Normal text"
    assert sanitize_cell(None) == ""
    assert sanitize_cell(42) == 42


def test_csv_export(auth_client, user):
    company = make_company(user, "Export SA")
    make_application(user, company, "=cmd|' /C calc'!A0", notes="Accents éàù")
    response = auth_client.get("/applications/export/csv")
    assert response.status_code == 200
    assert response.mimetype == "text/csv"
    assert "attachment" in response.headers["Content-Disposition"]
    text = response.data.decode("utf-8-sig")
    assert text.splitlines()[0].startswith("Intitulé du poste;Entreprise")
    assert "'=cmd" in text
    assert "Export SA" in text and "Accents éàù" in text


def test_xlsx_export(auth_client, user):
    company = make_company(user, "Excel SARL")
    make_application(user, company, "@malicious", notes="+danger")
    response = auth_client.get("/applications/export/xlsx")
    assert response.status_code == 200
    workbook = load_workbook(io.BytesIO(response.data))
    sheet = workbook["Candidatures"]
    assert sheet["A1"].value == "Intitulé du poste"
    assert sheet["A2"].value == "'@malicious"
    assert sheet["B2"].value == "Excel SARL"
    values = [cell.value for cell in sheet[2]]
    assert "'+danger" in values
    assert all(not (isinstance(v, str) and v.startswith("=")) for v in values)


def test_export_contains_only_current_user_data(auth_client, user, other_user):
    make_application(user, make_company(user, "Mine"), "My job")
    make_application(other_user, make_company(other_user, "Theirs"), "Their job")
    text = auth_client.get("/applications/export/csv").data.decode("utf-8-sig")
    assert "My job" in text and "Their job" not in text
