# Changelog

Todos los cambios relevantes del proyecto se documentan en este archivo. El formato sigue Keep a Changelog; las fechas corresponden a la integración o actualización documentada.

## [Unreleased]

### Documentación
- Sincronizado el estado de SYS-01, SYS-02, SYS-03, MAE-01 y MAE-02 con la evidencia disponible.
- Añadida matriz de trazabilidad del presupuesto.
- Añadida estrategia de pruebas frontend, distinguiendo build actual de pruebas de interacción pendientes.
- Actualizada la documentación de MAE-02 y arquitectura SYS-02.

## [0.1.0] - 2026-12-07

### Added
- Inicialización automática del registro físico anual (MAE-01).
- Consulta autenticada y de solo lectura de libros, tomos, folios y posiciones (MAE-02).
- Autenticación local con cuenta única, sesiones en memoria y recuperación mediante código local (SYS-03).
- Interfaz React/Vite y backend FastAPI como base de la aplicación local.

### Changed
- La arquitectura inicial PySide6 fue sustituida por interfaz web local en ventana de escritorio con pywebview.
- La consulta física se mantiene de solo lectura; no se ofrece CRUD manual.

### Security
- Contraseñas y códigos de recuperación almacenados mediante Argon2id; validación de peticiones loopback y cookie de sesión HttpOnly.

### Pending
- Importación y gestión funcional completa de informes finales (INF-01..INF-04).
- Respaldo local ZIP (SYS-04).
- Generación y exportación de certificados (CER-01..CER-03).
- Empaquetado y distribución final offline (SYS-05).
