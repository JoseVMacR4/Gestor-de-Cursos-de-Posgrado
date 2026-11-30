"""Defino las ubicaciones persistentes utilizadas por la aplicación."""

import os
import sys
from pathlib import Path


def get_database_path() -> Path:
    """Obtengo la ruta de SQLite fuera de la carpeta de instalación."""

    # Permito indicar una carpeta de datos personalizada sin cambiar el código.
    custom_data_dir = os.environ.get("GESTOR_POSGRADO_DATA_DIR")

    if custom_data_dir:
        data_dir = Path(custom_data_dir).expanduser()
    elif sys.platform == "win32":
        # En Windows guardo los datos del usuario en LOCALAPPDATA.
        data_dir = Path(
            os.environ.get(
                "LOCALAPPDATA",
                Path.home() / "AppData" / "Local",
            )
        )
    else:
        # En otros sistemas utilizo la ubicación de datos estándar del usuario.
        data_dir = Path(
            os.environ.get(
                "XDG_DATA_HOME",
                Path.home() / ".local" / "share",
            )
        )

    # Mantengo los datos de esta aplicación dentro de su propia carpeta.
    return (
        data_dir
        / "GestorCursosDePosgrado"
        / "gestor_cursos_posgrado.sqlite3"
    )
