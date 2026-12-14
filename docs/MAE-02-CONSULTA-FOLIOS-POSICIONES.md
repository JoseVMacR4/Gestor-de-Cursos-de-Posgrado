# MAE-02 — Consulta operativa de folios y posiciones

**Proyecto:** Gestor de Cursos de Posgrado  
**Versión de especificación:** 1.0  
**Fecha:** 2026-12-07  
**Estado:** IMPLEMENTADO, VALIDADO E INTEGRADO EN `main` (PR #14; merge commit `21ff61fa0a96725774521b612e7cd77d4accd06e`).
**Última actualización:** 2026-12-14.

## 1. Objetivo

Permitir consultar visualmente la estructura física del registro anual —libros, tomos, folios y sus posiciones— y conocer qué persona e informe ocupan una posición determinada. La funcionalidad será exclusivamente de consulta.

## 2. Alcance funcional aprobado

1. Mostrar los libros disponibles, identificados por su año.
2. Permitir seleccionar un libro y consultar sus tomos.
3. Permitir seleccionar un tomo y recorrer sus 200 folios.
4. Mostrar las 25 posiciones de cada folio.
5. Diferenciar claramente las posiciones ocupadas de las libres.
6. Al consultar una posición ocupada, mostrar los datos de referencia de la persona y del informe al que pertenece.
7. Permitir volver entre niveles de navegación sin perder la coherencia de la selección.

La interfaz debe mantener la jerarquía **Libro → Tomo → Folio → Posición**. No se introducen niveles ni entidades nuevas.

## 3. Información que se mostrará

### 3.1 En la vista de estructura

- Libro: año.
- Tomo: número dentro del libro.
- Folio: número dentro del tomo.
- Posición: número del 1 al 25.
- Estado de cada posición: ocupada o libre.

### 3.2 Detalle de una posición ocupada

Al seleccionar una posición ocupada se mostrará:

- Nombre completo de la persona.
- Tipo de persona: profesor o cursista.
- Número correlativo que tiene dentro de su informe.
- Título de la actividad/informe.
- Curso académico del informe.
- Ubicación física completa: libro (año), tomo, folio y posición.

No se mostrarán el carné de identidad ni otros datos personales que no sean necesarios para identificar la asignación. La consulta de una posición libre indicará únicamente que está libre; no presentará datos de persona o informe.

## 4. Reglas de negocio y restricciones

- Los datos deben reflejar la ocupación real almacenada en SQLite; no se mantendrán estados de ocupación duplicados o calculados de forma independiente.
- Se respetan los 200 folios por tomo y las 25 posiciones por folio.
- La secuencia interna de personas pertenece al informe y se conserva para identificación/orden interno. No es un número impreso. La numeración visible en cada folio corresponde exclusivamente a la posición física del 1 al 25 y se reinicia en cada folio.
- Los folios y posiciones se muestran en su orden físico.
- La consulta no modifica libros, tomos, folios, posiciones, informes, personas ni asignaciones.
- No se permiten altas, ediciones, eliminaciones, anulaciones, reasignaciones ni reutilización de posiciones.
- El acceso estará protegido por la autenticación local existente.
- Toda la funcionalidad debe operar 100 % offline.

## 5. Regla de representación e impresión\n\nLa posición física de cada folio se numera del 1 al 25. Al imprimir folios consecutivos, cada folio comienza nuevamente por 1; no se genera una secuencia impresa 26, 27 o superior. El correlativo interno de la persona, si se consulta en el detalle, es un dato distinto y nunca sustituye al número físico impreso. La futura salida impresa/PDF debe obtener el número desde la posición física del folio.\n\n## 6. Comportamiento de navegación

1. La pantalla inicial de MAE-02 presenta los libros disponibles.
2. Al seleccionar un libro se muestran sus tomos.
3. Al seleccionar un tomo se muestran sus folios.
4. Al seleccionar un folio se visualizan sus 25 posiciones.
5. Al seleccionar una posición ocupada se abre o presenta su detalle.
6. Al seleccionar una posición libre se informa su estado sin habilitar acciones de edición.
7. El usuario puede regresar al nivel anterior y seleccionar otro elemento.

La presentación visual concreta (tabla, cuadrícula, panel lateral o modal) se resolverá durante el diseño de interfaz, sin alterar el contenido ni las restricciones de esta especificación.

## 7. Criterios de aceptación

- [x] Se listan los libros disponibles y se puede seleccionar cada uno.
- [x] Se muestran los tomos correspondientes al libro seleccionado.
- [x] Cada tomo presenta exactamente 200 folios.
- [x] Cada folio presenta exactamente 25 posiciones.
- [x] El estado ocupado/libre coincide con las asignaciones reales de SQLite.
- [x] El detalle de una posición ocupada identifica persona, tipo, correlativo, informe, curso académico y ubicación completa.
- [x] El detalle no expone el carné de identidad ni datos personales innecesarios.
- [x] Una posición libre no muestra datos de persona o informe.
- [x] La navegación entre niveles funciona correctamente.
- [x] Las consultas requieren una sesión autenticada.
- [x] Ninguna operación de MAE-02 altera los datos persistidos.
- [x] La funcionalidad funciona sin conexión a Internet.

## 8. Pruebas previstas

### Backend
- Consultar libros, tomos, folios y posiciones con estructura completa.
- Verificar que la ocupación se deriva de las asignaciones reales.
- Consultar el detalle de posiciones ocupadas y comprobar sus relaciones con persona e informe.
- Consultar posiciones libres sin devolver datos asociados.
- Verificar autenticación y rechazo de acceso no autorizado.
- Comprobar que las consultas no modifican el estado de la base de datos.

### Frontend
- La interfaz de navegación y consulta está implementada en `frontend/src/App.tsx` y `frontend/src/styles.css`.
- La revisión local del usuario confirmó el funcionamiento visible del bloque.
- No existen todavía pruebas automatizadas de interacción/componentes frontend; la compilación de Vite/TypeScript no sustituye esas pruebas.
- Se propone cubrir navegación Libro → Tomo → Folio → Posición, estados ocupado/libre, detalle, carga, vacío y errores con la estrategia de `docs/PRUEBAS-FRONTEND.md`.

## 9. Archivos implementados

La implementación integrada utiliza los siguientes archivos y áreas:

- `backend/src/api/routes/physical_registry.py`
- `backend/src/services/physical_registry.py`
- Esquemas de respuesta API y pruebas backend relacionadas.
- Componentes, páginas, servicios y tipos del frontend que correspondan a la estructura real del repositorio.
- Pruebas frontend.
- Documentación de MAE-02 y el contexto del proyecto.

Los archivos indicados fueron contrastados con el árbol de `main` durante la actualización documental.

## 10. Fuera del alcance

- Crear, editar o eliminar libros, tomos, folios o posiciones.
- Registrar o editar informes, profesores o cursistas.
- Anular informes o modificar asignaciones físicas.
- Reutilizar posiciones libres dentro de un folio que ya fue utilizado por un informe anterior.
- Mostrar carnés de identidad u otros datos personales no necesarios.
- Exportar o imprimir libros/folios.
- Incorporar el módulo de Cursos como área independiente.
- Crear módulos independientes de Profesores o Cursistas.

## 11. Implementación, pruebas e integración

- Backend: `backend/src/services/physical_registry.py` y `backend/src/api/routes/physical_registry.py`.
- API: `GET /api/physical-registry/books` y `GET /api/physical-registry/positions/{position_id}`; ambas requieren autenticación.
- Frontend: `frontend/src/App.tsx` y `frontend/src/styles.css`.
- Pruebas backend: `tests/backend/test_physical_registry.py` y pruebas de API en `tests/backend/test_api.py`.
- CI: workflow específico MAE-02, con ejecución reportada satisfactoria; también se verificaron suite backend, compilación TypeScript/Vite y validaciones de MAE-01/SYS-01.
- Validación manual: el usuario ejecutó la aplicación local y revisó el bloque de interfaz.
- Limitación pendiente: no hay pruebas automatizadas de interacción frontend. La estrategia está documentada en `docs/PRUEBAS-FRONTEND.md`.
- Integración: PR #14, merge commit `21ff61fa0a96725774521b612e7cd77d4accd06e`.

La funcionalidad MAE-02 está implementada en el alcance aprobado y es de solo lectura. Las mejoras de pruebas frontend son una tarea de calidad posterior; no alteran el estado de integración actual.
