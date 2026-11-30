# Gestor de Cursos de Posgrado

Sistema de gestión de cursos de posgrado para centralizar la información de los cursos impartidos, su registro y la automatización de certificados expedidos.

## Objetivo

Facilitar la administración de cursos de posgrado, organizar sus informes finales, gestionar registros físicos y automatizar la generación de certificados, manteniendo la información local y disponible sin conexión a Internet.

## Arquitectura

Aplicación de escritorio Windows con interfaz web local, empaquetada para funcionar como programa independiente y completamente offline.

| Componente | Tecnología |
|---|---|
| Frontend | React + TypeScript + Vite |
| Backend | Python 3.12 + FastAPI + Uvicorn |
| Base de datos | SQLite 3 |
| ORM | SQLAlchemy 2 |
| Escritorio | pywebview |
| Documentos Word | python-docx |
| PDF | ReportLab |
| Seguridad | bcrypt o argon2-cffi |
| Empaquetado | PyInstaller 6 |
| Tests | pytest + Vitest |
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

Actualmente en preparación e inicio de implementación de la **Fase 1**.

### Fases previstas

- **Fase 1:** modelado de base de datos, arquitectura, login local, gestión de libros/tomos y folios operativos.
- **Fase 2:** importación, registro, visualización y edición de informes finales; sistema de respaldos locales.
- **Fase 3:** generación y exportación de certificados PDF; empaquetado y distribución.

## Documentación

- `PROJECT_CONTEXT.md` — contexto, estado actual, cronología y próximos pasos.
- `DECISIONS.md` — registro de decisiones arquitectónicas y funcionales.
- `DOC_GUIDE.md` — normas para la documentación del proyecto.
- `MODEL_ROL.md` — protocolo de trabajo, autorizaciones y control de cambios.

## Instalación y ejecución

Las instrucciones de instalación, configuración, ejecución y pruebas se incorporarán cuando se cree la estructura de código y se establezcan los entornos de desarrollo.

## Estado de desarrollo

Este proyecto se encuentra en desarrollo. Las tecnologías y decisiones arquitectónicas indicadas han sido aprobadas, pero no todas las funcionalidades están implementadas.
