# MAE-01 — Registro físico anual

## Alcance aprobado

El registro físico es de consulta, no de mantenimiento manual. La aplicación crea automáticamente el Libro del año al iniciar por primera vez y su primer Tomo; no se ofrecen operaciones de alta, edición o eliminación para el usuario.

- Cada Tomo contiene 200 lados físicos: anverso y vuelta de cada uno de los 100 folios numerados.
- Los lados se almacenan en orden físico: 1 = Folio 1; 2 = Folio 1 vuelta; 3 = Folio 2; 4 = Folio 2 vuelta; ...; 199 = Folio 100; 200 = Folio 100 vuelta.
- Cada lado contiene exactamente 25 posiciones.
- La capacidad total se mantiene en 5.000 posiciones por Tomo.
- La inicialización puede repetirse sin duplicar el Libro ni su primer Tomo.
- Al cambiar el año, se crea el Libro correspondiente al nuevo año.
- La creación automática de tomos adicionales al agotarse el actual permanece en el servicio de informes existente.

## Numeración oficial de folio y vuelta

- El anverso de cada folio se identifica como **Folio N** y muestra las posiciones 1 a 25.
- La vuelta se identifica como **Folio N vuelta** y muestra las posiciones 26 a 50.
- Los 25 registros de la vuelta mantienen sus 25 espacios internos; el número mostrado se obtiene sumando 25 a la posición interna.
- Por ejemplo, el primer espacio de Folio 1 vuelta se muestra como 26 y el último como 50.
- La secuencia interna de personas de un informe continúa correlativamente y no sustituye la numeración física impresa.

## Cierre de posiciones sobrantes

Cada informe comienza en el siguiente lado físico que no haya sido utilizado por un informe anterior. Si el informe termina antes de completar las 25 posiciones de ese lado, las posiciones restantes quedan **cerradas / no disponibles**. No se asignan a ninguna persona, no se reutilizan y no deben mostrarse como libres.

Si el informe termina exactamente en la posición 25 o 50, no queda remanente por cerrar. El siguiente informe comienza en el lado físico siguiente.

La migración 0008 conserva los identificadores y asignaciones existentes y reconstruye el cierre histórico marcando como no disponibles las posiciones posteriores a la última posición ocupada de cada lado previamente utilizado.

## Implementación

- Creación de estructura: backend/src/services/volume_service.py.
- Inicialización anual y consulta: backend/src/services/physical_registry.py.
- Asignación transaccional y cierre del remanente: backend/src/services/report_service.py.
- Migración: backend/migrations/0008_close_unused_folio_slots.py.
- Consulta: GET /api/physical-registry/books, protegida por autenticación. Devuelve libros, tomos, folios, lado (anverso/vuelta), posiciones y estado ocupado/libre/no disponible.
- Pruebas: tests/backend/test_physical_registry.py y tests/backend/test_report_service.py.

## Estado

La estructura de 200 lados se conserva para no alterar identificadores históricos. La nueva representación y el estado persistente de cierre se implementan en la rama feature/mae-01-folio-vuelta-closure; pendientes la validación automatizada de GitHub Actions y la integración mediante PR.
