"""Pruebo la conversión local y aislada de documentos Word .doc heredados."""

from pathlib import Path
from types import SimpleNamespace

import pytest

from backend.src.services import legacy_doc_conversion as converter


def test_conversion_uses_temporary_profile_and_returns_generated_docx(monkeypatch):
    """Compruebo que el conversor trabaja en una carpeta temporal y devuelve el DOCX."""
    commands = []

    def fake_run(command, **kwargs):
        commands.append((command, kwargs))
        output_directory = Path(command[command.index("--outdir") + 1])
        (output_directory / "cr03_legacy.docx").write_bytes(b"PK DOCX convertido")
        return SimpleNamespace(returncode=0, stdout="", stderr="")

    monkeypatch.setattr(converter, "find_libreoffice_executable", lambda: "/usr/bin/soffice")
    monkeypatch.setattr(converter.subprocess, "run", fake_run)

    result = converter.convert_legacy_doc_to_docx(b"contenido DOC")

    assert result == b"PK DOCX convertido"
    command, kwargs = commands[0]
    assert command[0] == "/usr/bin/soffice"
    assert command[command.index("--convert-to") + 1] == "docx"
    assert "-env:UserInstallation=" in command[1]
    assert command[-1].endswith("cr03_legacy.doc")
    assert kwargs["timeout"] == converter.MAX_CONVERSION_SECONDS
    assert kwargs["capture_output"] is True


def test_conversion_reports_missing_libreoffice(monkeypatch):
    """Informo cuando el equipo no tiene disponible el conversor local."""
    monkeypatch.setattr(converter, "find_libreoffice_executable", lambda: None)

    with pytest.raises(converter.LibreOfficeUnavailableError, match="LibreOffice Writer"):
        converter.convert_legacy_doc_to_docx(b"contenido DOC")


def test_conversion_rejects_oversized_legacy_document():
    """Aplico al formato heredado el mismo límite de tamaño que al DOCX."""
    with pytest.raises(converter.LegacyDocConversionError, match="10 MB"):
        converter.convert_legacy_doc_to_docx(b"x" * (converter.MAX_DOCX_BYTES + 1))


def test_conversion_reports_timeout(monkeypatch):
    """Evito que un documento problemático bloquee indefinidamente el backend."""
    def timeout(*_args, **_kwargs):
        raise converter.subprocess.TimeoutExpired(cmd="soffice", timeout=60)

    monkeypatch.setattr(converter, "find_libreoffice_executable", lambda: "/usr/bin/soffice")
    monkeypatch.setattr(converter.subprocess, "run", timeout)

    with pytest.raises(converter.LegacyDocConversionError, match="tiempo máximo"):
        converter.convert_legacy_doc_to_docx(b"contenido DOC")
