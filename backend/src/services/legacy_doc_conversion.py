"""Convierto documentos Word binarios .doc a DOCX usando LibreOffice local."""

import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

from backend.src.services.docx_import_service import MAX_DOCX_BYTES


MAX_CONVERSION_SECONDS = 60


class LibreOfficeUnavailableError(RuntimeError):
    """Indico que falta el conversor local necesario para archivos .doc."""


class LegacyDocConversionError(RuntimeError):
    """Indico que LibreOffice no pudo convertir el documento heredado."""


def _office_candidates(directory: Path) -> list[Path]:
    """Localizo instalaciones portables colocadas junto a la aplicación."""
    return [
        directory / "LibreOffice" / "program" / "soffice.com",
        directory / "LibreOffice" / "program" / "soffice.exe",
        directory / "LibreOffice" / "program" / "soffice",
        directory / "libreoffice" / "program" / "soffice.exe",
        directory / "libreoffice" / "program" / "soffice",
        directory / "program" / "soffice.com",
        directory / "program" / "soffice.exe",
        directory / "program" / "soffice",
        directory / "soffice.com",
        directory / "soffice.exe",
        directory / "soffice",
    ]


def find_libreoffice_executable() -> str | None:
    """Busco LibreOffice por configuración, PATH, instalación estándar o paquete portable."""
    configured = os.environ.get("GESTOR_LIBREOFFICE_PATH")
    if configured:
        configured_path = Path(configured).expanduser()
        if configured_path.is_dir():
            candidates = _office_candidates(configured_path)
        else:
            candidates = [configured_path]
            located = shutil.which(configured)
            if located:
                candidates.insert(0, Path(located))
        for candidate in candidates:
            if candidate.is_file():
                return str(candidate)

    for command in ("soffice.com", "soffice", "libreoffice"):
        located = shutil.which(command)
        if located:
            return located

    application_directories = [Path(sys.executable).resolve().parent]
    extracted_directory = getattr(sys, "_MEIPASS", None)
    if extracted_directory:
        application_directories.append(Path(extracted_directory))
    project_directory = Path(__file__).resolve().parents[3]
    application_directories.append(project_directory)

    candidates: list[Path] = []
    for directory in application_directories:
        candidates.extend(_office_candidates(directory))

    if os.name == "nt":
        for environment_key in ("PROGRAMFILES", "PROGRAMFILES(X86)"):
            program_files = os.environ.get(environment_key)
            if program_files:
                candidates.extend(_office_candidates(Path(program_files)))

    for candidate in candidates:
        if candidate.is_file():
            return str(candidate)
    return None


def convert_legacy_doc_to_docx(content: bytes) -> bytes:
    """Convierto un .doc en una carpeta temporal y devuelvo el DOCX sin persistir archivos."""
    if not content:
        raise LegacyDocConversionError("El documento .doc está vacío.")
    if len(content) > MAX_DOCX_BYTES:
        raise LegacyDocConversionError("El documento supera el tamaño máximo permitido de 10 MB.")

    executable = find_libreoffice_executable()
    if executable is None:
        raise LibreOfficeUnavailableError(
            "Para analizar archivos .doc es necesario tener LibreOffice Writer instalado "
            "localmente. La conversión se realiza sin conexión a Internet."
        )

    try:
        with tempfile.TemporaryDirectory(prefix="gestor-cr03-doc-") as temporary_directory:
            temporary_path = Path(temporary_directory)
            output_directory = temporary_path / "converted"
            profile_directory = temporary_path / "lo-profile"
            output_directory.mkdir()
            source_path = temporary_path / "cr03_legacy.doc"
            converted_path = output_directory / "cr03_legacy.docx"
            source_path.write_bytes(content)

            command = [
                executable,
                f"-env:UserInstallation={profile_directory.as_uri()}",
                "--headless",
                "--nologo",
                "--nodefault",
                "--nolockcheck",
                "--nofirststartwizard",
                "--convert-to",
                "docx",
                "--outdir",
                str(output_directory),
                str(source_path),
            ]
            completed = subprocess.run(
                command,
                capture_output=True,
                text=True,
                timeout=MAX_CONVERSION_SECONDS,
                check=False,
                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
            )
            if completed.returncode != 0 or not converted_path.is_file():
                raise LegacyDocConversionError(
                    "No se pudo convertir el archivo .doc. Comprueba que sea un documento "
                    "Word válido y que contenga el modelo CR-03."
                )

            converted_content = converted_path.read_bytes()
            if not converted_content or len(converted_content) > MAX_DOCX_BYTES:
                raise LegacyDocConversionError(
                    "El documento convertido está vacío o supera el tamaño máximo permitido de 10 MB."
                )
            return converted_content
    except subprocess.TimeoutExpired as error:
        raise LegacyDocConversionError(
            "La conversión del documento .doc superó el tiempo máximo permitido."
        ) from error
    except OSError as error:
        raise LegacyDocConversionError(
            "No se pudo ejecutar LibreOffice para convertir el documento .doc."
        ) from error
