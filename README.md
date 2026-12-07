# Gestor de Cursos de Posgrado

Sistema de gestión de cursos de posgrado para centralizar la información de los cursos impartidos, su registro y la automatización de certificados expedidos.

## Objetivo

Facilitar la administración de cursos de posgrado, organizar sus informes finales, gestionar registros físicos y automatizar la generación de certificados, manteniendo la información local y disponible sin conexión a Internet.

## Arquitectura

Aplicación de escritorio Windows con interfaz web local. El empaquetado final como programa portable completamente offline todavía está pendiente en SYS-05.

| Componente | Tecnología |
|---|---|
| Frontend | React + TypeScript + Vite |
| Backend | Python 3.12 + FastAPI + Uvicorn |
| Base de datos | SQLite 3 |
| ORM | SQLAlchemy 2 |
| Escritorio | pywebview |
| Documentos Word | python-docx |
| PDF | ReportLab |
| Seguridad | Argon2id (`argon2-cffi`) |
| Empaquetado | PyInstaller 6 |
| Tests actuales | pytest; TypeScript + Vite build |
| Calidad | Ruff |

## Reglas fundamentales

- Conservar el alcance funcional y las reglas de negocio aprobadas.
- Funcionamiento 100 % offline.
- No depender de servicios externos, CDN ni APIs remotas.
- La API local solo debe escuchar en `127.0.0.1`.
- Mantener la jerarquía de registros Libro → Tomo → Folio → Número.
- Cada libro corresponde a un año.
- Cada tomo contiene 200 folios.
- Cada folio representa 25 espacios físicos.
- Cada informe ocupa posiciones consecutivas desde el primer folio vacío.
- Los espacios sobrantes de un informe no se reutilizan para otro.

## Estado del proyecto

SYS-01, SYS-03, MAE-01 y MAE-02 están implementados, validados e integrados. SYS-02 dispone de infraestructura integrada; la aceptación del empaquetado final offline corresponde a SYS-05. INF-01, INF-03, INF-04, SYS-04, CER-01..03 y SYS-05 siguen pendientes; INF-02 cuenta con preparación parcial de dominio, pero no con flujo funcional completo.

### Fases previstas

- **Fase 1:** modelado de base de datos, arquitectura, login local, gestión de libros/tomos y folios operativos.
- **Fase 2:** importación, registro, visualización y edición de informes finales; sistema de respaldos locales.
- **Fase 3:** generación y exportación de certificados PDF; empaquetado y distribución.

## Documentación

- `PROJECT_CONTEXT.md` — contexto, estado actual, cronología y próximos pasos.
- `DECISIONS.md` — registro de decisiones arquitectónicas y funcionales.
- `docs/SYS-03-SEGURIDAD.md` — diseño técnico, flujos y validación de la seguridad local.
- `DOC_GUIDE.md` — normas para la documentación del proyecto.
- `docs/TRACEABILIDAD-REQUERIMIENTOS.md` — matriz de trazabilidad del presupuesto.
- `docs/PRUEBAS-FRONTEND.md` — estrategia de pruebas de interfaz.
- `CHANGELOG.md` — historial de cambios.
- `docs/TRACEABILIDAD-REQUERIMIENTOS.md` — matriz presupuesto/implementación/pruebas.
- `docs/PRUEBAS-FRONTEND.md` — estrategia de pruebas de interfaz.
- `CHANGELOG.md` — historial de cambios.
- `MODEL_ROL.md` — protocolo de trabajo, autorizaciones y control de cambios.

## Instalación y ejecución

### Requisitos de desarrollo

- Python 3.12.
- Node.js 22 y npm.
- Git.

### Preparación

Desde la raíz del repositorio, crea el entorno virtual e instala las dependencias:

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r backend\requirements-dev.txt
```

Instala las dependencias del frontend:

```powershell
cd frontend
npm install
cd ..
```

### Inicio local

Desde la raíz del repositorio, ejecuta:

```powershell
.\scripts\dev.ps1
```

Abre `http://127.0.0.1:5173` en el navegador. El script inicia FastAPI y Vite; pulsa `Ctrl+C` en esa terminal para detenerlos.

La base de datos de desarrollo se guarda en la ubicación local configurada por la aplicación. Para usar otra carpeta, define `GESTOR_POSGRADO_DATA_DIR` antes de iniciar el script.

Este modo permite probar la interfaz y la API desde el navegador. No es todavía el ejecutable de escritorio empaquetado.

## Estado de desarrollo

Este proyecto se encuentra en desarrollo. SYS-01, SYS-03, MAE-01 y MAE-02 están implementados, validados e integrados en `main`. SYS-02 tiene infraestructura implementada; el empaquetado final sigue pendiente en SYS-05. El resto de funcionalidades continúa sujeto al cronograma y alcance aprobados.
