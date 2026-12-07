"""Compruebo la lectura del modelo oficial CR-03 y sus filas ampliadas."""

from io import BytesIO

from docx import Document

from backend.src.services.docx_import_service import parse_cr03_document


def build_cr03(professor_count: int = 1, student_count: int = 1) -> bytes:
    """Construyo un DOCX sintético con la misma organización de las dos tablas CR-03."""
    document = Document()

    general = document.add_table(rows=4, cols=5)
    general.cell(0, 0).merge(general.cell(0, 4)).text = (
        "CR-03 República de Cuba Ministerio de Salud Pública "
        "INFORME FINAL DE LA ACTIVIDAD DE POSTGRADO"
    )
    general.cell(1, 0).merge(general.cell(1, 4)).text = (
        "CURSO ACADEMICO: 2026-2027 Libro No: 4 Folio No: 1 Dictamen: APROBADO\n"
        "Tipo de Actividad: Curso Título: Actualización médica\n"
        "CEMS que ejecutó: Facultad de Ciencias Médicas Sede: Hospital\n"
        "Nivel ejecución: Provincial No. De horas impartidas: 40\n"
        "No. Participantes: 31 Fecha inicio: 01/02/2026 "
        "Fecha terminación: 10/02/2026\n"
        "No créditos a otorgar a los cursistas: 2"
    )
    general.cell(2, 0).merge(general.cell(2, 4)).text = (
        "PROFESORES QUE IMPARTIERON LA ACTIVIDAD"
    )
    for index, value in enumerate(
        ("No.", "Nombres y Apellidos", "Carné Identidad",
         "No. Horas Impartidas", "No. Créditos otorgados")
    ):
        general.cell(3, index).text = value

    for index in range(professor_count):
        cells = general.add_row().cells
        cells[0].text = str(index + 1)
        cells[1].text = f"Profesor {index + 1}"
        cells[2].text = f"ID-P{index + 1}"
        cells[3].text = "40"
        cells[4].text = "2"

    footer = general.add_row()
    footer.cells[0].merge(footer.cells[-1]).text = (
        "Vto. Bno. D. Dra. Directora Firma: \n"
        "Vice Director Docente Institución Sede"
    )

    students = document.add_table(rows=2, cols=6)
    students.cell(0, 0).merge(students.cell(0, 5)).text = (
        "RELACIÓN DE LOS CURSISTAS CON EVALUACIÓN SATISFACTORIA"
    )
    for index, value in enumerate(
        ("No.", "Nombres y Apellidos", "Carné Identidad",
         "Procedencia", "Nota", "Especialidad")
    ):
        students.cell(1, index).text = value

    for index in range(student_count):
        cells = students.add_row().cells
        cells[0].text = str(index + 1)
        cells[1].text = f"Cursista {index + 1}"
        cells[2].text = f"ID-C{index + 1}"
        cells[3].text = "Hospital"
        cells[4].text = "5"
        cells[5].text = "Medicina"

    footer = students.add_row()
    footer.cells[0].merge(footer.cells[-1]).text = (
        "Certifico: La veracidad de los datos expresados en este informe final"
    )

    output = BytesIO()
    document.save(output)
    return output.getvalue()


def test_parser_extracts_general_data_and_both_people_tables():
    """Verifico la extracción de campos, personas y cantidad de cursistas."""
    result = parse_cr03_document(build_cr03())

    assert result["format"] == "CR-03"
    assert result["data"]["report"]["academic_year"] == "2026-2027"
    assert result["data"]["report"]["title"] == "Actualización médica"
    assert result["data"]["report"]["activity_type"] == "Curso"
    assert result["data"]["report"]["teaching_hours"] == "40"
    assert result["data"]["report"]["student_credits"] == "2"
    assert result["data"]["report"]["ruling"] == "APROBADO"
    assert "book_number" not in result["data"]["report"]
    assert "folio_number" not in result["data"]["report"]
    assert result["data"]["report"]["start_date"] == "2026-02-01"
    assert result["data"]["report"]["end_date"] == "2026-02-10"
    assert result["data"]["report"]["participants_count"] == 1
    assert len(result["data"]["professors"]) == 1
    assert len(result["data"]["students"]) == 1
    assert result["data"]["approval"]["vice_director_name"] == "Dra. Directora"


def test_parser_accepts_more_than_thirty_people_without_truncation():
    """Compruebo que las 30 filas impresas en el modelo no sean un límite."""
    result = parse_cr03_document(build_cr03(32, 31))

    assert len(result["data"]["professors"]) == 32
    assert len(result["data"]["students"]) == 31
    assert result["data"]["report"]["participants_count"] == 31


def test_parser_rejects_non_docx_and_oversized_documents():
    """Rechazo archivos que no cumplen el formato o el tamaño permitido."""
    import pytest

    with pytest.raises(ValueError, match="DOCX válido"):
        parse_cr03_document(b"no es un docx")
    with pytest.raises(ValueError, match="10 MB"):
        parse_cr03_document(b"PK" + b"x" * (10 * 1024 * 1024))
