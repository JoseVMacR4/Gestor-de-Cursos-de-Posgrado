"""Compruebo la importación CR-03 y el guardado seguro de borradores."""

import shutil
import subprocess
from datetime import date
from decimal import Decimal

from fastapi.testclient import TestClient
from sqlalchemy import select

from backend.src.api.app import create_app
from backend.src.models import FolioEntry, Report, ReportApproval, ReportPerson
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


def _create_legacy_doc_file(tmp_path):
    """Genero un DOC binario con tablas HTML para conservar la estructura del CR-03."""
    import pytest

    executable = shutil.which("soffice") or shutil.which("libreoffice")
    if executable is None:
        pytest.skip("LibreOffice Writer no está instalado en este entorno de pruebas.")

    source_directory = tmp_path / "doc-source"
    output_directory = tmp_path / "doc-output"
    source_directory.mkdir()
    output_directory.mkdir()
    source_path = source_directory / "cr03.html"
    source_path.write_text(
        """<!doctype html>
<html lang="es">
<head><meta charset="utf-8"><title>CR-03</title></head>
<body>
<table border="1">
  <tr><td colspan="5">CR-03 República de Cuba Ministerio de Salud Pública INFORME FINAL DE LA ACTIVIDAD DE POSTGRADO</td></tr>
  <tr><td colspan="5">
    CURSO ACADEMICO: 2026-2027 Libro No: 4 Folio No: 1 Dictamen: APROBADO<br>
    Tipo de Actividad: Curso Título: Actualización médica<br>
    CEMS que ejecutó: Facultad de Ciencias Médicas Sede: Hospital<br>
    Nivel ejecución: Provincial No. De horas impartidas: 40<br>
    No. Participantes: 1 Fecha inicio: 01/02/2026 Fecha terminación: 10/02/2026<br>
    No créditos a otorgar a los cursistas: 1
  </td></tr>
  <tr><td colspan="5">PROFESORES QUE IMPARTIERON LA ACTIVIDAD</td></tr>
  <tr><th>No.</th><th>Nombres y Apellidos</th><th>Carné Identidad</th><th>No. Horas Impartidas</th><th>No. Créditos otorgados</th></tr>
  <tr><td>1</td><td>Profesor 1</td><td>00000000001</td><td>40</td><td>1</td></tr>
  <tr><td colspan="5">Vto. Bno. D. Dra. Directora Firma:</td></tr>
</table>
<table border="1">
  <tr><td colspan="6">RELACIÓN DE LOS CURSISTAS CON EVALUACIÓN SATISFACTORIA</td></tr>
  <tr><th>No.</th><th>Nombres y Apellidos</th><th>Carné Identidad</th><th>Procedencia</th><th>Nota</th><th>Especialidad</th></tr>
  <tr><td>1</td><td>Cursista 1</td><td>00000100001</td><td>Hospital</td><td>5</td><td>Medicina</td></tr>
  <tr><td colspan="6">Certifico: La veracidad de los datos expresados en este informe final</td></tr>
</table>
</body>
</html>
""",
        encoding="utf-8",
    )
    profile_path = (tmp_path / "libreoffice-profile").resolve()
    result = subprocess.run(
        [
            executable,
            f"-env:UserInstallation={profile_path.as_uri()}",
            "--headless",
            "--nologo",
            "--nodefault",
            "--nolockcheck",
            "--nofirststartwizard",
            "--convert-to",
            "doc:MS Word 97",
            "--outdir",
            str(output_directory),
            str(source_path),
        ],
        capture_output=True,
        text=True,
        timeout=60,
        check=False,
    )
    legacy_path = output_directory / "cr03.doc"
    assert result.returncode == 0, result.stderr or result.stdout
    assert legacy_path.is_file()
    return legacy_path.read_bytes()


def test_preview_accepts_legacy_doc_and_returns_extracted_data(tmp_path):
    """Convierto un CR-03 a DOC binario y verifico su importación real mediante la API."""
    _app, client = authenticated_client(tmp_path)
    try:
        legacy_doc = _create_legacy_doc_file(tmp_path)
        response = client.post(
            "/api/reports/import/preview",
            files={"document": ("cr03.doc", legacy_doc, "application/msword")},
        )
        assert response.status_code == 200, response.json()
        assert response.json()["format"] == "CR-03"
        assert response.json()["data"]["report"]["title"] == "Actualización médica"
        assert len(response.json()["data"]["professors"]) == 1
        assert len(response.json()["data"]["students"]) == 1
    finally:
        client.__exit__(None, None, None)


def test_preview_reports_missing_local_converter_for_legacy_doc(tmp_path, monkeypatch):
    """Devuelvo un mensaje claro cuando el equipo no tiene LibreOffice instalado."""
    from backend.src.services import legacy_doc_conversion

    monkeypatch.setattr(legacy_doc_conversion, "find_libreoffice_executable", lambda: None)
    _app, client = authenticated_client(tmp_path)
    try:
        response = client.post(
            "/api/reports/import/preview",
            files={"document": ("cr03.doc", b"contenido DOC", "application/msword")},
        )
        assert response.status_code == 503
        assert "LibreOffice Writer" in response.json()["detail"]
    finally:
        client.__exit__(None, None, None)


def test_preview_rejects_unsupported_document_extension(tmp_path):
    """Rechazo formatos que no forman parte de la importación CR-03."""
    _app, client = authenticated_client(tmp_path)
    try:
        response = client.post(
            "/api/reports/import/preview",
            files={"document": ("cr03.pdf", b"%PDF-1.4", "application/pdf")},
        )
        assert response.status_code == 415
        assert ".doc o .docx" in response.json()["detail"]
    finally:
        client.__exit__(None, None, None)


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
                "teaching_hours": "40",
                "student_credits": "99",
                "participants_count": 99,
                "professors": [{
                    "full_name": "Profesora Principal",
                    "identity_card": "00000000001",
                    "teaching_hours": "40",
                    "credits_awarded": "2",
                }],
                "students": [{
                    "full_name": "Cursista Uno",
                    "identity_card": "00000000002",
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
            assert report.student_credits == 1
            assert report.participants_count == 1
            assert people[0].credits_awarded == 2
            assert [person.sequence_number for person in people] == [1, 2]
            assert [person.person_type for person in people] == ["PROFESSOR", "STUDENT"]
            assert assignments == []
    finally:
        client.__exit__(None, None, None)


def test_incomplete_draft_can_be_saved_without_professors_or_required_fields(tmp_path):
    """Conservo un borrador incompleto para que el usuario pueda corregirlo después."""
    app, client = authenticated_client(tmp_path)
    try:
        response = client.post(
            "/api/reports/drafts",
            json={"professors": []},
        )
        assert response.status_code == 201
        assert response.json()["status"] == "DRAFT"
        drafts = client.get("/api/reports/drafts").json()
        assert drafts[0]["corrections_count"] > 0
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
                    "identity_card": "00000000001",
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


def test_read_draft_returns_complete_review_data(tmp_path):
    """Recupero los datos de un borrador para continuar su revisión."""
    app, client = authenticated_client(tmp_path)
    try:
        created = client.post(
            "/api/reports/drafts",
            json={
                "title": "Borrador recuperable",
                "vice_director_name": "Dra. Directora",
                "professors": [{
                    "full_name": "Profesora Principal",
                    "identity_card": "00000000001",
                    "teaching_hours": "40",
                    "credits_awarded": "2",
                }],
                "students": [{
                    "full_name": "Cursista Uno",
                    "identity_card": "00000000002",
                    "origin": "Hospital",
                    "grade": "5",
                    "specialty": "Medicina",
                }],
            },
        )
        report_id = created.json()["id"]
        response = client.get(f"/api/reports/drafts/{report_id}")

        assert response.status_code == 200
        payload = response.json()
        assert payload["data"]["report"]["title"] == "Borrador recuperable"
        assert payload["data"]["professors"][0]["full_name"] == "Profesora Principal"
        assert payload["data"]["students"][0]["grade"] == "5"
        assert payload["data"]["approval"]["vice_director_name"] == "Dra. Directora"
    finally:
        client.__exit__(None, None, None)


def test_update_draft_replaces_reviewed_data_without_assignments(tmp_path):
    """Actualizo los datos revisados sin crear ubicaciones físicas."""
    app, client = authenticated_client(tmp_path)
    try:
        created = client.post(
            "/api/reports/drafts",
            json={
                "title": "Título inicial",
                "professors": [{
                    "full_name": "Profesora Inicial",
                    "identity_card": "00000000001",
                    "teaching_hours": "40",
                    "credits_awarded": "2",
                }],
                "students": [],
            },
        )
        report_id = created.json()["id"]
        updated = client.put(
            f"/api/reports/drafts/{report_id}",
            json={
                "title": "Título corregido",
                "vice_director_name": "Dra. Directora",
                "professors": [{
                    "full_name": "Profesora Corregida",
                    "identity_card": "00000000003",
                    "teaching_hours": "32",
                    "credits_awarded": "1.5",
                }],
                "students": [{
                    "full_name": "Nuevo Cursista",
                    "identity_card": "00000000002",
                    "origin": "Hospital",
                    "grade": "4",
                    "specialty": "Pediatría",
                }],
            },
        )

        assert updated.status_code == 200
        assert updated.json()["status"] == "DRAFT"
        assert updated.json()["physical_assignments_created"] == 0
        with app.state.session_factory() as session:
            report = session.get(Report, report_id)
            people = session.scalars(
                select(ReportPerson)
                .where(ReportPerson.report_id == report_id)
                .order_by(ReportPerson.sequence_number)
            ).all()
            assert report.title == "Título corregido"
            assert [person.full_name for person in people] == [
                "Profesora Corregida", "Nuevo Cursista"
            ]
            assert session.scalars(select(FolioEntry)).all() == []
    finally:
        client.__exit__(None, None, None)


def test_registered_report_cannot_be_reopened_as_a_draft(tmp_path):
    """No permito recuperar un informe que ya fue registrado definitivamente."""
    from backend.src.models import ReportPerson
    from backend.src.services.report_service import register_report
    from backend.src.services.physical_registry import ensure_current_book

    app, client = authenticated_client(tmp_path)
    try:
        with app.state.session_factory() as session:
            book = ensure_current_book(session, 2026)
            report = Report(
                book_id=book.id,
                academic_year="2026-2027",
                activity_type="Curso",
                title="Informe registrado",
                executing_cems="Facultad",
                venue="Hospital",
                execution_level="Provincial",
                teaching_hours=40,
                start_date=date(2026, 2, 1),
                end_date=date(2026, 2, 2),
                student_credits=2,
                participants_count=0,
                ruling="Aprobado",
            )
            session.add(report)
            session.flush()
            session.add(ReportApproval(report_id=report.id, vice_director_name="Dra. Directora"))
            session.add(ReportPerson(
                report_id=report.id,
                person_type="PROFESSOR",
                sequence_number=1,
                full_name="Profesora Principal",
                identity_card="00000000001",
                teaching_hours=40,
                credits_awarded=2,
            ))
            session.commit()
            report_id = report.id
            register_report(session, report_id)

        response = client.get(f"/api/reports/drafts/{report_id}")
        assert response.status_code == 404
    finally:
        client.__exit__(None, None, None)


def _create_registered_report(app) -> int:
    """Preparo un informe válido y lo registro con las asignaciones físicas reales."""
    from backend.src.services.physical_registry import ensure_current_book
    from backend.src.services.report_service import register_report

    with app.state.session_factory() as session:
        book = ensure_current_book(session, 2026)
        report = Report(
            book_id=book.id,
            academic_year="2026-2027",
            activity_type="Curso",
            title="Informe registrado de prueba",
            executing_cems="Facultad",
            venue="Hospital",
            execution_level="Provincial",
            teaching_hours=40,
            start_date=date(2026, 2, 1),
            end_date=date(2026, 2, 2),
            student_credits=1,
            participants_count=0,
            ruling="Aprobado",
        )
        session.add(report)
        session.flush()
        session.add(ReportApproval(report_id=report.id, vice_director_name="Dra. Directora"))
        session.add(ReportPerson(
            report_id=report.id,
            person_type="PROFESSOR",
            sequence_number=1,
            full_name="Profesora Principal",
            identity_card="00000000001",
            teaching_hours=40,
            credits_awarded=1,
        ))
        session.commit()
        report_id = report.id
        register_report(session, report_id)
        return report_id


def test_invalid_identity_card_is_kept_as_pending_correction(tmp_path):
    """Permito guardar el carné incompleto y reflejo la corrección pendiente."""
    _app, client = authenticated_client(tmp_path)
    try:
        response = client.post("/api/reports/drafts", json={
            "professors": [{
                "full_name": "Profesora Principal",
                "identity_card": "1234567890",
                "teaching_hours": "40",
            }],
            "students": [],
        })
        assert response.status_code == 201
        listed = client.get("/api/reports/drafts").json()
        assert listed[0]["corrections_count"] > 0
    finally:
        client.__exit__(None, None, None)


def test_server_calculates_activity_credits_and_preserves_professor_credits(tmp_path):
    """El servidor calcula créditos generales y conserva los créditos declarados del profesor."""
    app, client = authenticated_client(tmp_path)
    try:
        response = client.post("/api/reports/drafts", json={
            "teaching_hours": "59",
            "student_credits": "9",
            "professors": [{
                "full_name": "Profesora Principal",
                "identity_card": "00000000001",
                "teaching_hours": "59",
                "credits_awarded": "9",
            }],
            "students": [],
        })
        assert response.status_code == 201
        with app.state.session_factory() as session:
            report = session.get(Report, response.json()["id"])
            person = session.scalar(select(ReportPerson).where(ReportPerson.report_id == report.id))
            assert Decimal(str(report.student_credits)) == Decimal("1")
            assert Decimal(str(person.credits_awarded)) == Decimal("9")
    finally:
        client.__exit__(None, None, None)


def test_pending_report_can_be_deleted_with_its_dependent_data(tmp_path):
    """Elimino un borrador y compruebo que no queden personas ni referencias huérfanas."""
    app, client = authenticated_client(tmp_path)
    try:
        created = client.post("/api/reports/drafts", json={
            "title": "Pendiente eliminable",
            "vice_director_name": "Dra. Directora",
            "professors": [{
                "full_name": "Profesora Principal",
                "identity_card": "00000000001",
                "teaching_hours": "40",
            }],
            "students": [],
        })
        report_id = created.json()["id"]
        response = client.delete(f"/api/reports/drafts/{report_id}")
        assert response.status_code == 200
        assert response.json() == {"id": report_id, "deleted": True}
        with app.state.session_factory() as session:
            assert session.get(Report, report_id) is None
            assert session.scalars(select(ReportPerson).where(ReportPerson.report_id == report_id)).all() == []
    finally:
        client.__exit__(None, None, None)


def test_registered_reports_have_a_read_only_list_and_detail(tmp_path):
    """Expongo los informes registrados junto con su ubicación física."""
    app, client = authenticated_client(tmp_path)
    try:
        report_id = _create_registered_report(app)
        response = client.get("/api/reports/registered")
        assert response.status_code == 200
        item = next(row for row in response.json() if row["id"] == report_id)
        assert item["status"] == "REGISTERED"
        assert item["book_year"] == 2026
        assert item["first_position"] == {"volume": 1, "folio": 1, "position": 1}
        detail = client.get(f"/api/reports/registered/{report_id}")
        assert detail.status_code == 200
        assert detail.json()["physical_assignments"][0]["position_number"] == 1
    finally:
        client.__exit__(None, None, None)


def test_registered_report_cannot_be_deleted_from_pending_endpoint(tmp_path):
    """Rechazo el borrado de un informe que ya ocupa posiciones físicas."""
    app, client = authenticated_client(tmp_path)
    try:
        report_id = _create_registered_report(app)
        response = client.delete(f"/api/reports/drafts/{report_id}")
        assert response.status_code == 409
    finally:
        client.__exit__(None, None, None)


def test_register_draft_assigns_physical_positions_from_current_book(tmp_path):
    """Registro un borrador válido y compruebo que recibe posiciones físicas."""
    _app, client = authenticated_client(tmp_path)
    try:
        created = client.post("/api/reports/drafts", json={
            "academic_year": "2026-2027",
            "activity_type": "Curso",
            "title": "Informe listo para registrar",
            "executing_cems": "Facultad",
            "venue": "Hospital",
            "execution_level": "Provincial",
            "teaching_hours": "30",
            "start_date": "2026-02-01",
            "end_date": "2026-02-10",
            "student_credits": "1",
            "participants_count": 0,
            "ruling": "Aprobado",
            "vice_director_name": "Dra. Directora",
            "professors": [{
                "full_name": "Profesora Principal",
                "identity_card": "00000000001",
                "teaching_hours": "30",
                "credits_awarded": "1",
            }],
            "students": [],
        })
        assert created.status_code == 201
        report_id = created.json()["id"]

        registered = client.post(f"/api/reports/drafts/{report_id}/register")
        assert registered.status_code == 200
        assert registered.json()["status"] == "REGISTERED"
        assert registered.json()["physical_assignments_created"] == 1
        assert client.get(f"/api/reports/drafts/{report_id}").status_code == 404
        assert any(item["id"] == report_id for item in client.get("/api/reports/registered").json())
    finally:
        client.__exit__(None, None, None)



def test_register_rejects_report_without_vice_director_name(tmp_path):
    """No permito el registro definitivo si falta el visto bueno obligatorio."""
    _app, client = authenticated_client(tmp_path)
    try:
        created = client.post("/api/reports/drafts", json={
            "academic_year": "2025",
            "activity_type": "Curso",
            "title": "Informe sin visto bueno",
            "executing_cems": "Facultad",
            "venue": "Hospital",
            "execution_level": "Provincial",
            "teaching_hours": "30",
            "start_date": "2026-02-01",
            "end_date": "2026-02-10",
            "ruling": "Aprobado",
            "professors": [{
                "full_name": "Profesora Principal",
                "identity_card": "00000000001",
                "teaching_hours": "30",
                "credits_awarded": "1",
            }],
            "students": [],
        })
        assert created.status_code == 201
        registered = client.post(f"/api/reports/drafts/{created.json()['id']}/register")
        assert registered.status_code == 422
        assert "Vice Director Docente" in registered.json()["detail"]
    finally:
        client.__exit__(None, None, None)


def test_draft_rejects_termination_date_today_or_later(tmp_path):
    """Impido guardar una fecha de terminación que no sea anterior al día actual."""
    _app, client = authenticated_client(tmp_path)
    try:
        response = client.post("/api/reports/drafts", json={
            "start_date": "2026-02-01",
            "end_date": date.today().isoformat(),
            "professors": [],
            "students": [],
        })
        assert response.status_code == 422
        assert "anterior al día de hoy" in response.json()["detail"]
    finally:
        client.__exit__(None, None, None)

def test_draft_rejects_start_date_after_today(tmp_path):
    """Impido guardar una fecha de inicio futura, aunque la terminación sea válida."""
    from datetime import timedelta

    _app, client = authenticated_client(tmp_path)
    try:
        response = client.post("/api/reports/drafts", json={
            "start_date": (date.today() + timedelta(days=1)).isoformat(),
            "end_date": (date.today() - timedelta(days=1)).isoformat(),
            "professors": [],
            "students": [],
        })
        assert response.status_code == 422
        assert "fecha de inicio" in response.json()["detail"]
        assert "posterior al día de hoy" in response.json()["detail"]
    finally:
        client.__exit__(None, None, None)


def test_report_draft_schema_rejects_invalid_academic_year_and_non_numeric_credits():
    """Rechazo cursos académicos incorrectos y créditos que no sean numéricos."""
    import pytest
    from pydantic import ValidationError
    from backend.src.api.schemas.report_import_schema import ReportDraftInput

    with pytest.raises(ValidationError):
        ReportDraftInput(academic_year="2025-2027")
    with pytest.raises(ValidationError):
        ReportDraftInput(professors=[{"credits_awarded": "muchos"}])
    assert ReportDraftInput(academic_year="2025").academic_year == "2025"
    assert ReportDraftInput(academic_year="2025-2026").academic_year == "2025-2026"
