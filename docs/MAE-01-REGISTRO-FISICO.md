# MAE-01 — Registro físico anual

## Alcance aprobado

El registro físico es de consulta, no de mantenimiento manual. La aplicación crea automáticamente el Libro del año al iniciar por primera vez y su primer Tomo; no se ofrecen operaciones de alta, edición o eliminación para el usuario.

- Cada Tomo se genera con 200 Folios.
- Cada Folio se genera con 25 posiciones.
- La inicialización puede repetirse sin duplicar el Libro ni su primer Tomo.
- Al cambiar el año, se crea el Libro correspondiente al nuevo año.
- La creación automática de tomos adicionales al agotarse el actual permanece en el servicio de informes existente.

## Regla de numeración para impresión\n\nCada Folio contiene exactamente 25 posiciones físicas, numeradas del 1 al 25. Al imprimir un libro/folio o un informe distribuido en varios folios, la numeración visible se reinicia en cada folio: 1..25, 1..25, etc. Nunca se imprime 26 o un valor superior. Esta regla solo define la representación impresa; no altera la asignación ni la secuencia interna de personas almacenada. La futura maquetación PDF deberá tomar el número de posición del folio, no el correlativo interno del informe.\n\n## Implementación

- Servicio: `backend/src/services/physical_registry.py`.
- Arranque: la inicialización se ejecuta después de aplicar migraciones y preparar la fábrica de sesiones.
- Consulta: `GET /api/physical-registry/books`, protegida por autenticación. Devuelve libros, tomos, folios y posiciones con su estado de ocupación.
- Pruebas: `tests/backend/test_physical_registry.py`.

## Estado

Implementado y fusionado en `main` mediante el PR #9. La validación local del usuario pasó 3 pruebas específicas y 107 pruebas del backend. Posteriormente se incorporó el flujo automatizado de GitHub Actions mediante el PR #11, cuya ejecución [#47847139149](https://github.com/JoseVMacR4/Gestor-de-Cursos-de-Posgrado/actions/runs/47847139149) terminó correctamente: 3 pruebas específicas de MAE-01 y 107 pruebas del backend aprobadas, con 3 advertencias deprecadas de Starlette/FastAPI y 0 fallos.
