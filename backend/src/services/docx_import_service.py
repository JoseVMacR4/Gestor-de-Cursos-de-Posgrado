"""Leo, normalizo y valido documentos CR-03 sin modificar el registro físico."""

from datetime import datetime
from decimal import Decimal, InvalidOperation
from io import BytesIO
import re
import unicodedata
import zipfile

from docx import Document
from docx.opc.exceptions import PackageNotFoundError


MAX_DOCX_BYTES = 10 * 1024 * 1024
FIELD_PATTERNS = (
    ("academic_year", r"CURSO\s+ACAD[EÉ]MICO"),
    ("_ignored_book_number", r"LIBRO\s+NO\.?"),
    ("_ignored_folio_number", r"FOLIO\s+NO\.?"),
    ("ruling", r"DICTAMEN"),
    ("activity_type", r"TIPO\s+DE\s+ACTIVIDAD"),
    ("title", r"T[IÍ]TULO"),
    ("executing_cems", r"CEMS\s+QUE\s+EJECUT[ÓO]"),
    ("venue", r"SEDE"),
    ("execution_level", r"NIVEL\s+(?:DE\s+)?EJECUCI[ÓO]N"),
    ("teaching_hours", r"NO\.?\s*(?:DE\s*)?HORAS\s+IMPARTIDAS"),
    ("declared_participants", r"NO\.?\s*PARTICIPANTES"),
    ("start_date", r"FECHA\s+(?:DE\s+)?INICIO"),
    ("end_date", r"FECHA\s+(?:DE\s+)?TERMINACI[ÓO]N"),
    ("student_credits", r"NO\.?\s*CR[EÉ]DITOS\s+A\s+OTORGAR\s+A\s+(?:LOS\s+)?CURSISTAS"),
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
    """Normalizo tildes, mayúsculas y espacios para reconocer variantes de rótulos."""
    decomposed = unicodedata.normalize("NFKD", value)
    without_marks = "".join(
        character for character in decomposed
        if not unicodedata.combining(character)
    )
    return re.sub(r"\s+", " ", without_marks).strip().casefold()


def _clean_value(value: str) -> str | None:
    """Retiro relleno de las celdas sin alterar el contenido significativo."""
    cleaned = re.sub(r"[\t\r\n]+", " ", value)
    cleaned = re.sub(r"\s+", " ", cleaned).strip()
    cleaned = cleaned.strip(" _")
    return cleaned or None


def _parse_decimal(value: str) -> Decimal:
    """Interpreto números escritos con coma decimal o separadores de millares."""
    normalized = re.sub(r"\s+", "", value)
    if "," in normalized and "." in normalized:
        if normalized.rfind(",") > normalized.rfind("."):
            normalized = normalized.replace(".", "").replace(",", ".")
        else:
            normalized = normalized.replace(",", "")
    else:
        normalized = normalized.replace(",", ".")
    result = Decimal(normalized)
    if not result.is_finite() or result < 0:
        raise InvalidOperation
    return result


def _decimal_text(value: Decimal | None) -> str | None:
    """Devuelvo un decimal sin ceros finales ni notación exponencial."""
    return format(value.normalize(), "f") if value is not None else None


def _complete_credits(hours: Decimal | None) -> Decimal | None:
    """Completo un crédito por cada bloque de treinta horas, sin redondear hacia arriba."""
    if hours is None:
        return None
    return Decimal(int(hours // Decimal("30")))


def _extract_general_fields(text: str) -> tuple[dict, list[str]]:
    """Extraigo valores entre rótulos y calculo los créditos según las horas reales."""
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

    for field_name in ("teaching_hours", "declared_participants", "student_credits"):
        raw = raw_values.get(field_name)
        if raw is None:
            values[field_name] = None
            continue
        try:
            values[field_name] = _decimal_text(_parse_decimal(raw))
        except (InvalidOperation, ValueError):
            values[field_name] = None
            warnings.append(f"El valor de {field_name} no es un número válido: {raw}")

    for field_name in ("start_date", "end_date"):
        raw = raw_values.get(field_name)
        if raw is None:
            values[field_name] = None
            continue
        parsed = None
        for date_format in (
            "%d/%m/%Y", "%d-%m-%Y", "%Y-%m-%d", "%d.%m.%Y",
            "%d/%m/%y", "%d-%m-%y",
        ):
            try:
                parsed = datetime.strptime(raw, date_format).date()
                break
            except ValueError:
                continue
        if parsed is None:
            warnings.append(f"La fecha {field_name} no se pudo interpretar: {raw}")
            values[field_name] = None
        else:
            values[field_name] = parsed.isoformat()

    hours = None
    if values.get("teaching_hours") is not None:
        hours = Decimal(str(values["teaching_hours"]))
    calculated = _complete_credits(hours)
    declared_credits = (
        Decimal(str(values["student_credits"]))
        if values.get("student_credits") is not None else None
    )
    if calculated is not None:
        values["student_credits"] = _decimal_text(calculated)
        if declared_credits is not None and declared_credits != calculated:
            warnings.append(
                "Los créditos de los cursistas no coinciden con las horas de la actividad; "
                f"se calculó el valor correcto: {_decimal_text(calculated)}."
            )

    for field_name in (
        "academic_year", "ruling", "activity_type", "title",
        "executing_cems", "venue", "execution_level",
        "teaching_hours", "start_date", "end_date", "student_credits",
    ):
        if values.get(field_name) is None:
            warnings.append(f"Falta completar el campo general: {field_name}.")

    if values.get("start_date") and values.get("end_date"):
        if values["end_date"] < values["start_date"]:
            warnings.append("La fecha de terminación es anterior a la fecha de inicio.")
    return values, warnings


def _iter_nested_tables(tables):
    """Recorro tablas principales y tablas anidadas que pueden aparecer tras convertir DOC heredado."""
    visited: set[int] = set()
    pending = list(tables)
    while pending:
        table = pending.pop(0)
        identity = id(table._tbl)
        if identity in visited:
            continue
        visited.add(identity)
        yield table
        for row in table.rows:
            seen_cells: set[int] = set()
            for cell in row.cells:
                cell_identity = id(cell._tc)
                if cell_identity in seen_cells:
                    continue
                seen_cells.add(cell_identity)
                pending.extend(cell.tables)


def _unique_table_text(table) -> str:
    """Evito repetir celdas combinadas e incluyo el contenido de tablas anidadas."""
    parts: list[str] = []
    for current_table in _iter_nested_tables([table]):
        for row in current_table.rows:
            seen_cells: set[int] = set()
            for cell in row.cells:
                cell_identity = id(cell._tc)
                if cell_identity in seen_cells:
                    continue
                seen_cells.add(cell_identity)
                if cell.text.strip():
                    parts.append(cell.text)
    return "\n".join(parts)


def _find_header_row(table, required_labels: tuple[str | tuple[str, ...], ...]) -> int:
    """Localizo encabezados aunque varíen las tildes o algunos nombres de columna."""
    for index, row in enumerate(table.rows):
        row_text = _normalize(" ".join(cell.text for cell in row.cells))
        if all(
            any(_normalize(alias) in row_text for alias in (label if isinstance(label, tuple) else (label,)))
            for label in required_labels
        ):
            return index
    raise ValueError("No se reconoce el encabezado de una tabla del CR-03.")


def _row_cells(row) -> list[str | None]:
    """Conservo las columnas de la tabla y evito duplicar una celda combinada."""
    values: list[str | None] = []
    seen_cells: set[int] = set()
    for cell in row.cells:
        identity = id(cell._tc)
        if identity in seen_cells:
            values.append(None)
        else:
            seen_cells.add(identity)
            values.append(_clean_value(cell.text))
    return values


def _read_people_rows(table, header_index: int, kind: str) -> tuple[list[dict], list[str]]:
    """Leo todas las filas numeradas aunque existan separadores o espacios intermedios."""
    people: list[dict] = []
    warnings: list[str] = []
    for row in table.rows[header_index + 1:]:
        cells = _row_cells(row)
        if not cells or not any(cells):
            continue
        first = cells[0]
        if first is None:
            warnings.append(f"Se encontró una fila de {kind} sin número de orden.")
            continue
        if not first.isdigit():
            # No detengo la lectura por una fila en blanco o un rótulo intermedio.
            normalized = _normalize(" ".join(value or "" for value in cells))
            if any(marker in normalized for marker in ("visto bueno", "vto", "certifico", "firma")):
                break
            continue

        values = cells[1:]
        if kind == "profesores":
            person = {
                "table_number": int(first),
                "full_name": values[0] if len(values) > 0 else None,
                "identity_card": values[1] if len(values) > 1 else None,
                "teaching_hours": None,
                "credits_awarded": None,
            }
            hours = None
            try:
                hours = _parse_decimal(values[2]) if len(values) > 2 and values[2] else None
                person["teaching_hours"] = _decimal_text(hours)
            except (InvalidOperation, ValueError):
                warnings.append(f"El profesor {first} tiene horas impartidas no válidas.")
            try:
                declared = _parse_decimal(values[3]) if len(values) > 3 and values[3] else None
            except (InvalidOperation, ValueError):
                declared = None
                warnings.append(f"El profesor {first} tiene créditos no válidos.")
            calculated = _complete_credits(hours)
            person["credits_awarded"] = _decimal_text(calculated)
            if declared is not None and calculated is not None and declared != calculated:
                warnings.append(
                    f"Los créditos del profesor {first} no coinciden con sus horas; "
                    f"se calculó {_decimal_text(calculated)}."
                )
            if calculated is None and len(values) > 3 and values[3]:
                warnings.append(f"No se pudieron calcular los créditos del profesor {first}.")
        else:
            person = {
                "table_number": int(first),
                "full_name": values[0] if len(values) > 0 else None,
                "identity_card": values[1] if len(values) > 1 else None,
                "origin": values[2] if len(values) > 2 else None,
                "grade": values[3] if len(values) > 3 else None,
                "specialty": values[4] if len(values) > 4 else None,
            }
        people.append(person)

        if person.get("identity_card") and not re.fullmatch(r"\d{11}", person["identity_card"]):
            warnings.append(f"El carné de identidad de la fila {first} de {kind} debe contener exactamente 11 dígitos.")
        missing = [
            field for field in (
                ("full_name", "identity_card", "teaching_hours")
                if kind == "profesores"
                else ("full_name", "identity_card", "origin", "grade", "specialty")
            )
            if not person.get(field)
        ]
        if missing:
            warnings.append(f"La fila {first} de {kind} necesita completar: {', '.join(missing)}.")
    return people, warnings


def _extract_vice_director_name(text: str) -> str | None:
    """Intento recuperar el nombre junto a las variantes comunes del visto bueno."""
    patterns = (
        r"(?:Vto\.?\s*Bno\.?\s*D\.?|Visto\s+Bueno\s+De)\s*(.*?)\s+Firma\s*:",
        r"(?:Vice\s*Director\s*Docente)\s*:?\s*(.*?)\s+Firma\s*:",
    )
    for pattern in patterns:
        match = re.search(pattern, text, re.IGNORECASE | re.DOTALL)
        if match:
            return _clean_value(match.group(1))
    return None


def parse_cr03_document(content: bytes) -> dict:
    """Interpreto las tablas CR-03 por sus secciones y encabezados, no por índices fijos."""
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

    general_table = None
    student_table = None
    for table in _iter_nested_tables(document.tables):
        normalized_text = _normalize(_unique_table_text(table))
        if "profesores que impartieron la actividad" in normalized_text:
            general_table = table
        if "relacion de los cursistas con evaluacion satisfactoria" in normalized_text:
            student_table = table
    if general_table is None or student_table is None:
        raise ValueError(
            "No se reconocen las secciones de profesores y cursistas del modelo CR-03."
        )

    general_text = _unique_table_text(general_table)
    general, warnings = _extract_general_fields(general_text)
    professor_header = _find_header_row(
        general_table,
        (("No.", "N.º", "Numero", "Número"), ("Nombres y Apellidos", "Nombre y apellidos", "Nombre completo"), ("Carné", "Carnet", "Identidad"), "Horas"),
    )
    student_header = _find_header_row(
        student_table,
        (("No.", "N.º", "Numero", "Número"), ("Nombres y Apellidos", "Nombre y apellidos", "Nombre completo"), ("Carné", "Carnet", "Identidad"),
         ("Procedencia", "Centro de procedencia"), ("Nota", "Calificación")),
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
    if declared is not None and Decimal(declared) != Decimal(len(students)):
        warnings.append(
            "El número de participantes declarado no coincide con la cantidad de "
            "cursistas identificados; se utilizará el conteo real."
        )

    general["participants_count"] = len(students)
    return {
        "format": "CR-03",
        "data": {
            "report": general,
            "professors": professors,
            "students": students,
            "approval": {
                "vice_director_name": _extract_vice_director_name(general_text),
                "coordinator_name": professors[0]["full_name"] if professors else None,
            },
        },
        "warnings": warnings,
    }
