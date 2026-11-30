# DECISIONS — Registro de decisiones del proyecto

> Registro histórico de las decisiones aprobadas para el proyecto
> Gestor-de-Cursos-de-Posgrado.
>
> Cada entrada documenta el contexto, las opciones consideradas,
> la decisión elegida, sus motivos y su estado actual.
>
> Las decisiones sustituidas se conservan para mantener la trazabilidad.
> Una decisión no autoriza por sí misma su implementación.

---

## [2026-11-30] Arquitectura web local empaquetada como aplicación Windows

- **Contexto:**
  Se desea disponer de una aplicación Windows con ventana propia,
  interfaz web moderna y funcionamiento completamente offline.
  La arquitectura inicial basada en PySide6 se considera sustituible
  por una solución web local empaquetada.

- **Opciones consideradas:**
  - A: Aplicación web local dentro de una ventana nativa de escritorio.
  - B: Aplicación web local abierta directamente en Chrome o Edge.
  - C: Aplicación híbrida basada en Electron.

- **Elegida y por qué:**
  Opción A: aplicación web local dentro de una ventana nativa de Windows.
  Se elige para modernizar la interfaz y facilitar su evolución,
  manteniendo Python como núcleo de negocio y SQLite como almacenamiento local.

- **Stack tecnológico aprobado:**
  - Frontend: React + TypeScript + Vite.
  - Backend: Python 3.12 + FastAPI + Uvicorn.
  - Escritorio: pywebview.
  - Base de datos: SQLite 3.
  - ORM: SQLAlchemy 2.
  - Documentos: python-docx.
  - PDF: ReportLab.
  - Contraseñas: bcrypt o argon2-cffi.
  - Configuración: python-dotenv.
  - Empaquetado: PyInstaller 6.
  - Pruebas: pytest y Vitest.
  - Calidad de código Python: Ruff.

- **Condiciones obligatorias:**
  - Mantener todas las reglas de negocio aprobadas.
  - Mantener el alcance funcional existente.
  - No añadir ni eliminar funcionalidades por esta decisión.
  - Funcionamiento 100 % offline.
  - No depender de CDN, servicios remotos ni APIs externas.
  - La API local debe escuchar exclusivamente en 127.0.0.1.
  - La aplicación debe disponer de una ventana propia de Windows.
  - La distribución debe contemplar los recursos necesarios para funcionar sin conexión.

- **Implementación:**
  La aprobación de esta arquitectura no significa que esté implementada.
  Los detalles técnicos pendientes deberán resolverse durante los requerimientos correspondientes.

- **Estado:** VIGENTE.
- **Aprobada por:** Usuario.
- **Fecha de aprobación:** 2026-11-30.
- **Commit:** `81e3c27f9344ea26687ec7330198831e8f64de70`.

---

## [2026-11-24] Reglas de jerarquía y numeración de registros

- **Contexto:**
  Cada libro corresponde a un año, se divide en tomos (200 folios por defecto;
  cada folio es una cuartilla física de 25 espacios, equivalente a 5.000 espacios
  por tomo). Cada informe debe iniciar en el primer folio vacío, sin reutilizar
  huecos sobrantes de folios de informes anteriores.

- **Opciones consideradas:**
  Numeración global continua sin reinicio vs. numeración correlativa (`1..N`)
  reiniciada por informe con conteo de posiciones/huecos no reutilizables en los folios.

- **Elegida y por qué:**
  Cada informe numera correlativamente desde `1` hasta el total de personas
  (`1` = profesor principal, luego demás profesores, luego cursistas), ocupando
  posiciones consecutivas en folios de 25 espacios a partir del primer folio vacío;
  los espacios sobrantes del último folio ocupado quedan vacíos/no ocupables para
  otros informes, manteniendo el seguimiento de fondo de posiciones y cuartillas
  para su posterior impresión física.

- **Estado:** VIGENTE.
- **Aprobada por:** Usuario.
- **Fecha de aprobación:** 2026-11-24.
- **Commit:** No consta en el registro disponible.

---

## [2026-11-24] Selección tecnológica inicial con PySide6

- **Contexto:**
  Se requiere una aplicación de escritorio local con login y respaldos locales
  (SYS-03, SYS-04), importación de informes `.docx` (INF-01), emisión masiva de
  certificados PDF (CER-01, CER-03), empaquetado ejecutable/portable (SYS-05),
  aislamiento total de dependencias y jerarquía de registro Libro → Tomo → Folio → Número.

- **Opciones consideradas:**
  Se consideró PySide6 frente a CustomTkinter. El contexto original también
  registra que la opción web local había sido descartada en esa etapa.

- **Elegida y por qué:**
  Se seleccionó inicialmente PySide6 para la interfaz de escritorio.
  También se aprobaron los siguientes criterios técnicos iniciales:
  - Python 3.12 y entorno virtual `.venv` obligatorio.
  - `.env` para configuración local, sin incluir secretos en el repositorio.
  - Rutas junto al ejecutable para facilitar la portabilidad y los respaldos.
  - SQLite 3 y SQLAlchemy 2.
  - `PRAGMA user_version` para el control de versión del esquema, evitando
    inicialmente la complejidad de Alembic en un empaquetado monousuario local.
  - `sqlite3.Connection.backup()` dentro de `.zip` para respaldos consistentes
    en caliente.
  - `audit_log` ligero para registrar operaciones clave.
  - PyInstaller 6 para el empaquetado portable.

- **Estado:** PARCIALMENTE SUSTITUIDA.
  La elección de PySide6 como interfaz gráfica queda sustituida por la decisión
  del 2026-11-30.

  Los criterios de SQLite, SQLAlchemy, `.venv`, `.env`, rutas portables,
  respaldos, auditoría y empaquetado permanecen como antecedentes del diseño
  inicial. Su compatibilidad y detalle de implementación deberán contrastarse
  con la arquitectura vigente antes de implementarlos.

- **Aprobada por:** Usuario.
- **Fecha de aprobación:** 2026-11-24.
- **Commit:** No consta en el registro disponible.
