"""Compruebo la importación CR-03 y el guardado seguro de borradores."""

from fastapi.testclient import TestClient
from sqlalchemy import select

from backend.src.api.app import create_app
from backend.src.models import FolioEntry, Report, ReportPerson
from tests.backend.test_docx_import_service import build_cr03


def authenticated_client(tmp_path):
    """Creo una aplicación aislada y una sesión local autenticada."""
    app = create_app(database_path=tmp_path / "reports.db")
    client = TestClient(app, base_url="http://127.0.0.1:80")
    client.__enter__()
    response = client.post(
        "/api/auth/setup",
        json={"username": "admin", "password": "clave-segura"},
    )
    assert response.status_code == 201
    return app, client


def test_preview_requires_authentication(tmp_path):
    """Impido analizar documentos sin una sesión local."""
    app = create_app(database_path=tmp_path / "reports-no-auth.db")
    with TestClient(app, base_url="http://127.0.0.1:80") as client:
        response = client.post(
            "/api/reports/import/preview",
            files={"document": ("cr03.docx", build_cr03(), "application/vnd.openxmlformats-officedocument.wordprocessingml.document")},
        )
    assert response.status_code == 401


def test_preview_returns_extracted_data_without_persisting(tmp_path):
    """Devuelvo la extracción y no creo informes ni asignaciones."""
    app, client = authenticated_client(tmp_path)
    try:
        response = client.post(
            "/api/reports/import/preview",
            files={"document": ("cr03.docx", build_cr03(), "application/vnd.openxmlformats-officedocument.wordprocessingml.document")},
        )
        assert response.status_code == 200
        assert response.json()["data"]["report"]["title"] == "Actualización médica"
        with app.state.session_factory() as session:
            assert session.scalars(select(Report)).all() == []
    finally:
        client.__exit__(None, None, None)


def test_preview_rejects_unknown_docx_structure(tmp_path):
    """No interpreto un DOCX válido que no corresponda al modelo CR-03."""
    app, client = authenticated_client(tmp_path)
    try:
        from io import BytesIO
        from docx import Document

        document = Document()
        output = BytesIO()
        document.save(output)
        response = client.post(
            "/api/reports/import/preview",
            files={"document": ("otro.docx", output.getvalue(), "application/vnd.openxmlformats-officedocument.wordprocessingml.document")},
        )
        assert response.status_code == 422
    finally:
        client.__exit__(None, None, None)


def test_save_draft_does_not_create_physical_assignments(tmp_path):
    """Guardo los datos revisados y confirmo que siguen sin posiciones físicas."""
    app, client = authenticated_client(tmp_path)
    try:
        response = client.post(
            "/api/reports/drafts",
            json={
                "academic_year": "2026-2027",
                "title": "Informe importado",
                "professors": [{
                    "full_name": "Profesora Principal",
                    "identity_card": "ID-P1",
                    "teaching_hours": "40",
                    "credits_awarded": "2",
                }],
                "students": [{
                    "full_name": "Cursista Uno",
                    "identity_card": "ID-C1",
                    "origin": "Hospital",
                    "grade": "5",
                    "specialty": "Medicina",
                }],
            },
        )
        assert response.status_code == 201
        assert response.json()["status"] == "DRAFT"
        assert response.json()["physical_assignments_created"] == 0

        with app.state.session_factory() as session:
            report = session.get(Report, response.json()["id"])
            people = session.scalars(
                select(ReportPerson)
                .where(ReportPerson.report_id == report.id)
                .order_by(ReportPerson.sequence_number)
            ).all()
            assignments = session.scalars(select(FolioEntry)).all()
            assert report.status == "DRAFT"
            assert report.book_id is None
            assert [person.sequence_number for person in people] == [1, 2]
            assert [person.person_type for person in people] == ["PROFESSOR", "STUDENT"]
            assert assignments == []
    finally:
        client.__exit__(None, None, None)


def test_draft_requires_at_least_one_professor(tmp_path):
    """No permito guardar un borrador sin profesor principal."""
    app, client = authenticated_client(tmp_path)
    try:
        response = client.post(
            "/api/reports/drafts",
            json={"professors": []},
        )
        assert response.status_code == 422
    finally:
        client.__exit__(None, None, None)


def test_list_drafts_returns_only_unregistered_reports(tmp_path):
    """Expongo borradores y sus cantidades sin revelar datos personales."""
    app, client = authenticated_client(tmp_path)
    try:
        client.post(
            "/api/reports/drafts",
            json={
                "professors": [{
                    "full_name": "Profesora Principal",
                    "identity_card": "ID-P1",
                    "teaching_hours": "40",
                    "credits_awarded": "2",
                }],
                "students": [],
            },
        )
        response = client.get("/api/reports/drafts")
        assert response.status_code == 200
        assert response.json()[0]["status"] == "DRAFT"
        assert response.json()[0]["professors_count"] == 1
        assert response.json()[0]["students_count"] == 0
        assert "identity_card" not in response.text
    finally:
        client.__exit__(None, None, None)
