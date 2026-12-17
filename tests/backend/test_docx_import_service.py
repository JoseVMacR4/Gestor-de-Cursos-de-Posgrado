"""Compruebo la lectura del modelo oficial CR-03 y sus filas ampliadas."""

from io import BytesIO

from docx import Document

from backend.src.services.docx_import_service import parse_cr03_document


def build_cr03(professor_count: int = 1, student_count: int = 1, activity_hours: str = "40", professor_hours: str = "40", student_credits: str = "1", professor_credits: str = "1", professor_identity_card: str = "00000000001", header_variant: bool = False, academic_year: str = "2026-2027") -> bytes:
    """Construyo un DOCX sintético con la misma organización de las dos tablas CR-03."""
    document = Document()

    general = document.add_table(rows=4, cols=5)
    general.cell(0, 0).merge(general.cell(0, 4)).text = (
        "CR-03 República de Cuba Ministerio de Salud Pública "
        "INFORME FINAL DE LA ACTIVIDAD DE POSTGRADO"
    )
    general.cell(1, 0).merge(general.cell(1, 4)).text = (
        f"CURSO ACADEMICO: {academic_year} Libro No: 4 Folio No: 1 Dictamen: APROBADO\n"
        "Tipo de Actividad: Curso Título: Actualización médica\n"
        "CEMS que ejecutó: Facultad de Ciencias Médicas Sede: Hospital\n"
        f"Nivel ejecución: Provincial No. De horas impartidas: {activity_hours}\n"
        "No. Participantes: 31 Fecha inicio: 01/02/2026 "
        "Fecha terminación: 10/02/2026\n"
        f"No créditos a otorgar a los cursistas: {student_credits}"
    )
    general.cell(2, 0).merge(general.cell(2, 4)).text = (
        "PROFESORES QUE IMPARTIERON LA ACTIVIDAD"
    )
    for index, value in enumerate(
        (("Número", "Nombre completo", "Carnet de identidad", "Horas impartidas", "Créditos") if header_variant
         else ("No.", "Nombres y Apellidos", "Carné Identidad",
               "No. Horas Impartidas", "No. Créditos otorgados"))
    ):
        general.cell(3, index).text = value

    for index in range(professor_count):
        cells = general.add_row().cells
        cells[0].text = str(index + 1)
        cells[1].text = f"Profesor {index + 1}"
        cells[2].text = professor_identity_card if index == 0 else f"{index + 1:011d}"
        cells[3].text = professor_hours
        cells[4].text = professor_credits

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
        (("Número", "Nombre completo", "Carnet de identidad", "Centro de procedencia", "Calificación", "Especialidad") if header_variant
         else ("No.", "Nombres y Apellidos", "Carné Identidad",
               "Procedencia", "Nota", "Especialidad"))
    ):
        students.cell(1, index).text = value

    for index in range(student_count):
        cells = students.add_row().cells
        cells[0].text = str(index + 1)
        cells[1].text = f"Cursista {index + 1}"
        cells[2].text = f"{index + 100001:011d}"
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
    assert result["data"]["report"]["student_credits"] == "1"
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


def test_parser_preserves_declared_credits_independently_of_hours():
    """Conservo los créditos escritos aunque las horas no formen bloques de treinta."""
    below = parse_cr03_document(build_cr03(activity_hours="29", professor_hours="29", student_credits="0", professor_credits="0"))
    completed = parse_cr03_document(build_cr03(activity_hours="30", professor_hours="30", student_credits="1", professor_credits="1"))
    assert below["data"]["report"]["student_credits"] == "0"
    assert below["data"]["professors"][0]["credits_awarded"] == "0"
    assert completed["data"]["report"]["student_credits"] == "1"
    assert completed["data"]["professors"][0]["credits_awarded"] == "1"


def test_parser_accepts_decimal_comma_and_reports_invalid_identity_card():
    """Normalizo horas decimales y advierto cuando el carné no tiene once dígitos."""
    result = parse_cr03_document(build_cr03(activity_hours="59,5", professor_hours="59,5"))
    assert result["data"]["report"]["teaching_hours"] == "59.5"
    assert result["data"]["report"]["student_credits"] == "1"

    invalid_card = parse_cr03_document(build_cr03(professor_identity_card="1234567890"))
    assert any("exactamente 11 dígitos" in warning for warning in invalid_card["warnings"])


def test_parser_preserves_two_credits_declared_in_cr03():
    """Compruebo que el segundo crédito se complete exactamente a las sesenta horas."""
    result = parse_cr03_document(build_cr03(activity_hours="60", professor_hours="60", student_credits="2", professor_credits="2"))
    assert result["data"]["report"]["student_credits"] == "2"
    assert result["data"]["professors"][0]["credits_awarded"] == "2"


def test_parser_recognizes_header_name_and_number_variants():
    """Reconozco columnas cuando el DOCX utiliza encabezados equivalentes."""
    result = parse_cr03_document(build_cr03(header_variant=True))
    assert result["data"]["professors"][0]["full_name"] == "Profesor 1"
    assert result["data"]["students"][0]["full_name"] == "Cursista 1"


def test_parser_calculates_credits_from_hours_and_ignores_declared_values():
    """Calculo los créditos por cada bloque completo de treinta horas impartidas."""
    result = parse_cr03_document(
        build_cr03(
            activity_hours="90",
            professor_hours="90",
            student_credits="2",
            professor_credits="4",
        )
    )
    assert result["data"]["report"]["student_credits"] == "3"
    assert result["data"]["professors"][0]["credits_awarded"] == "3"


def test_parser_counts_participants_from_detected_student_rows():
    """Calculo participantes contando las filas reales de cursistas."""
    result = parse_cr03_document(build_cr03(student_count=1))
    assert result["data"]["report"]["participants_count"] == 1
    assert not any("no coincide" in warning for warning in result["warnings"])


def test_parser_rejects_documents_without_professors_or_students():
    """No permito analizar un CR-03 que carezca de una de las dos relaciones."""
    import pytest

    with pytest.raises(ValueError, match="al menos un profesor"):
        parse_cr03_document(build_cr03(professor_count=0))
    with pytest.raises(ValueError, match="al menos un cursista"):
        parse_cr03_document(build_cr03(student_count=0))


def test_parser_warns_when_academic_year_is_not_two_consecutive_years():
    """Advierto si el curso académico no respeta el patrón AAAA-AAAA."""
    result = parse_cr03_document(build_cr03(academic_year="2025-2027"))
    assert any("curso académico" in warning and "2025-2026" in warning for warning in result["warnings"])
