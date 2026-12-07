# MAE-01 — Registro físico anual

## Alcance aprobado

El registro físico es de consulta, no de mantenimiento manual. La aplicación crea automáticamente el Libro del año al iniciar por primera vez y su primer Tomo; no se ofrecen operaciones de alta, edición o eliminación para el usuario.

- Cada Tomo se genera con 200 Folios.
- Cada Folio se genera con 25 posiciones.
- La inicialización puede repetirse sin duplicar el Libro ni su primer Tomo.
- Al cambiar el año, se crea el Libro correspondiente al nuevo año.
- La creación automática de tomos adicionales al agotarse el actual permanece en el servicio de informes existente.

## Implementación

- Servicio: `backend/src/services/physical_registry.py`.
- Arranque: la inicialización se ejecuta después de aplicar migraciones y preparar la fábrica de sesiones.
- Consulta: `GET /api/physical-registry/books`, protegida por autenticación. Devuelve libros, tomos, folios y posiciones con su estado de ocupación.
- Pruebas: `tests/backend/test_physical_registry.py`.

## Estado

Implementado y fusionado en `main` mediante el PR #9. La validación local del usuario pasó 3 pruebas específicas y 107 pruebas del backend. No se registró ejecución de GitHub Actions para este PR.
