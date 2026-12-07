"""Leo y valido documentos CR-03 sin modificar el registro físico."""

from datetime import datetime
from decimal import Decimal, InvalidOperation
from io import BytesIO
import re
import unicodedata
import zipfile

from docx import Document
from docx.opc.exceptions import PackageNotFoundError


MAX_DOCX_BYTES = 10 * 1024 * 1024

# Reconozco los rótulos impresos en el modelo oficial CR-03.
FIELD_PATTERNS = (
    ("academic_year", r"CURSO\s+ACAD[EÉ]MICO"),
    # Uso estos rótulos como separadores, pero no importo sus valores físicos.
    ("_ignored_book_number", r"LIBRO\s+NO\.?"),
    ("_ignored_folio_number", r"FOLIO\s+NO\.?"),
    ("ruling", r"DICTAMEN"),
    ("activity_type", r"TIPO\s+DE\s+ACTIVIDAD"),
    ("title", r"T[IÍ]TULO"),
    ("executing_cems", r"CEMS\s+QUE\s+EJECUT[ÓO]"),
    ("venue", r"SEDE"),
    ("execution_level", r"NIVEL\s+EJECUCI[ÓO]N"),
    ("teaching_hours", r"NO\.?\s*(?:DE\s*)?HORAS\s+IMPARTIDAS"),
    ("declared_participants", r"NO\.?\s*PARTICIPANTES"),
    ("start_date", r"FECHA\s+INICIO"),
    ("end_date", r"FECHA\s+TERMINACI[ÓO]N"),
    ("student_credits", r"NO\.?\s*CR[EÉ]DITOS\s+A\s+OTORGAR\s+A\s+LOS\s+CURSISTAS"),
    ("_ignored_professors_section", r"PROFESORES\s+QUE\s+IMPARTIERON\s+LA\s+ACTIVIDAD"),
)
FIELD_LABEL_RE = re.compile(
    "|".join(
        f"(?P<{name}>{pattern})"
        + ("" if name == "_ignored_professors_section" else r"\s*:")
        for name, pattern in FIELD_PATTERNS
    ),
    re.IGNORECASE,
)


def _normalize(value: str) -> str:
    """Normalizo texto para reconocer encabezados aunque cambien tildes o espacios."""
    decomposed = unicodedata.normalize("NFKD", value)
    without_marks = "".join(
        character for character in decomposed
        if not unicodedata.combining(character)
    )
    return re.sub(r"\s+", " ", without_marks).strip().casefold()


def _clean_value(value: str) -> str | None:
    """Retiro líneas de relleno del formulario sin alterar el contenido escrito."""
    cleaned = re.sub(r"\s+", " ", value).strip()
    cleaned = cleaned.strip(" _\t\r\n.")
    return cleaned or None


def _extract_general_fields(text: str) -> tuple[dict, list[str]]:
    """Extraigo los valores que aparecen entre los rótulos de la primera tabla."""
    matches = list(FIELD_LABEL_RE.finditer(text))
    raw_values: dict[str, str | None] = {}
    for index, match in enumerate(matches):
        next_start = matches[index + 1].start() if index + 1 < len(matches) else len(text)
        raw_values[match.lastgroup] = _clean_value(text[match.end():next_start])

    warnings: list[str] = []
    values: dict[str, object] = {}
    for field_name in (
        "academic_year", "ruling", "activity_type", "title",
        "executing_cems", "venue", "execution_level",
    ):
        values[field_name] = raw_values.get(field_name)

    for field_name in ("teaching_hours", "student_credits", "declared_participants"):
        raw = raw_values.get(field_name)
        if raw is None:
            values[field_name] = None
            continue
        try:
            numeric = Decimal(raw.replace(",", "."))
            if not numeric.is_finite():
                raise InvalidOperation
            values[field_name] = str(numeric)
        except (InvalidOperation, ValueError):
            values[field_name] = None
            warnings.append(f"El valor de {field_name} no es numérico: {raw}")

    for field_name in ("start_date", "end_date"):
        raw = raw_values.get(field_name)
        if raw is None:
            values[field_name] = None
            continue
        parsed = None
        for date_format in ("%d/%m/%Y", "%d-%m-%Y", "%Y-%m-%d", "%d.%m.%Y"):
            try:
                parsed = datetime.strptime(raw, date_format).date()
                break
            except ValueError:
                continue
        if parsed is None:
            warnings.append(
                f"La fecha {field_name} no se pudo interpretar: {raw}"
            )
            values[field_name] = None
        else:
            values[field_name] = parsed.isoformat()

    for field_name in (
        "academic_year", "ruling", "activity_type", "title",
        "executing_cems", "venue", "execution_level",
        "teaching_hours", "start_date", "end_date", "student_credits",
    ):
        if values.get(field_name) is None:
            warnings.append(f"Falta completar el campo general: {field_name}.")
    return values, warnings


def _unique_table_text(table) -> str:
    """Evito repetir texto cuando Word representa una celda combinada."""
    parts: list[str] = []
    for row in table.rows:
        seen_in_row: set[str] = set()
        for cell in row.cells:
            cell_text = cell.text
            if cell_text and cell_text not in seen_in_row:
                parts.append(cell_text)
                seen_in_row.add(cell_text)
    return "\\n".join(parts)


def _find_header_row(table, required_labels: tuple[str, ...]) -> int:
    """Localizo la fila de encabezados por sus nombres, no por una posición fija."""
    for index, row in enumerate(table.rows):
        row_text = _normalize(" ".join(cell.text for cell in row.cells))
        if all(_normalize(label) in row_text for label in required_labels):
            return index
    raise ValueError("No se reconoce el encabezado de una tabla del CR-03.")


def _read_people_rows(table, header_index: int, kind: str) -> tuple[list[dict], list[str]]:
    """Leo todas las filas pobladas, sin asumir que el modelo termina en 30."""
    people: list[dict] = []
    warnings: list[str] = []
    for row in table.rows[header_index + 1:]:
        cells = [_clean_value(cell.text) for cell in row.cells]
        if not cells or cells[0] is None:
            if any(cells):
                warnings.append(f"Se omitió una fila de {kind} sin número.")
            continue
        if not cells[0].isdigit():
            # Las filas finales contienen el visto bueno o la certificación.
            break
        values = cells[1:]
        if not any(values):
            continue

        if kind == "profesores":
            person = {
                "table_number": int(cells[0]),
                "full_name": values[0] if len(values) > 0 else None,
                "identity_card": values[1] if len(values) > 1 else None,
                "teaching_hours": values[2] if len(values) > 2 else None,
                "credits_awarded": values[3] if len(values) > 3 else None,
            }
            for field in ("teaching_hours", "credits_awarded"):
                raw = person[field]
                if raw is not None:
                    try:
                        person[field] = str(Decimal(raw.replace(",", ".")))
                    except (InvalidOperation, ValueError):
                        warnings.append(
                            f"El profesor {cells[0]} tiene un valor no numérico en {field}."
                        )
                        person[field] = None
        else:
            person = {
                "table_number": int(cells[0]),
                "full_name": values[0] if len(values) > 0 else None,
                "identity_card": values[1] if len(values) > 1 else None,
                "origin": values[2] if len(values) > 2 else None,
                "grade": values[3] if len(values) > 3 else None,
                "specialty": values[4] if len(values) > 4 else None,
            }
        people.append(person)

        missing = [
            field for field in (
                ("full_name", "identity_card", "teaching_hours", "credits_awarded")
                if kind == "profesores"
                else ("full_name", "identity_card", "origin", "grade", "specialty")
            )
            if not person.get(field)
        ]
        if missing:
            warnings.append(
                f"La fila {cells[0]} de {kind} necesita completar: {', '.join(missing)}."
            )
    return people, warnings


def _extract_vice_director_name(text: str) -> str | None:
    """Recupero el nombre escrito después del rótulo de visto bueno, si existe."""
    match = re.search(
        r"Vto\.?\s*Bno\.?\s*D\.?\s*(.*?)\s+Firma\s*:",
        text,
        re.IGNORECASE | re.DOTALL,
    )
    return _clean_value(match.group(1)) if match else None


def parse_cr03_document(content: bytes) -> dict:
    """Interpreto el CR-03 oficial y devuelvo datos preliminares para revisión."""
    if len(content) > MAX_DOCX_BYTES:
        raise ValueError("El documento supera el tamaño máximo permitido de 10 MB.")
    if not content.startswith(b"PK"):
        raise ValueError("El archivo no parece ser un documento DOCX válido.")
    try:
        with zipfile.ZipFile(BytesIO(content)) as archive:
            if "[Content_Types].xml" not in archive.namelist():
                raise ValueError("El archivo no contiene la estructura de un DOCX.")
        document = Document(BytesIO(content))
    except (PackageNotFoundError, zipfile.BadZipFile, KeyError, OSError) as error:
        raise ValueError("No se pudo abrir el documento DOCX.") from error

    if len(document.tables) < 2:
        raise ValueError("El documento no contiene las dos tablas del modelo CR-03.")

    general_table, student_table = document.tables[0], document.tables[1]
    general_text = "\n".join(cell.text for row in general_table.rows for cell in row.cells)
    student_text = "\n".join(cell.text for row in student_table.rows for cell in row.cells)

    if "profesores que impartieron la actividad" not in _normalize(general_text):
        raise ValueError("No se reconoce la sección oficial de profesores del CR-03.")
    if "relacion de los cursistas con evaluacion satisfactoria" not in _normalize(student_text):
        raise ValueError("No se reconoce la sección oficial de cursistas del CR-03.")

    general, warnings = _extract_general_fields(general_text)
    professor_header = _find_header_row(
        general_table, ("No.", "Nombres y Apellidos", "Carné", "Horas")
    )
    student_header = _find_header_row(
        student_table, ("No.", "Nombres y Apellidos", "Carné", "Procedencia", "Nota")
    )
    professors, professor_warnings = _read_people_rows(
        general_table, professor_header, "profesores"
    )
    students, student_warnings = _read_people_rows(
        student_table, student_header, "cursistas"
    )
    warnings.extend(professor_warnings)
    warnings.extend(student_warnings)

    if not professors:
        warnings.append("El informe debe incluir al menos un profesor.")
    if not students:
        warnings.append("No se identificaron cursistas en el documento.")

    declared = general.pop("declared_participants", None)
    if declared is not None:
        try:
            if Decimal(declared) != Decimal(len(students)):
                warnings.append(
                    "El número de participantes declarado no coincide con "
                    "la cantidad de cursistas identificados; se utilizará el conteo."
                )
        except InvalidOperation:
            pass

    general["participants_count"] = len(students)
    approval_text = "\n".join(
        cell.text for row in general_table.rows[-1:] for cell in row.cells
    )
    return {
        "format": "CR-03",
        "data": {
            "report": general,
            "professors": professors,
            "students": students,
            "approval": {
                "vice_director_name": _extract_vice_director_name(approval_text),
                "coordinator_name": (
                    professors[0]["full_name"] if professors else None
                ),
            },
        },
        "warnings": warnings,
    }
