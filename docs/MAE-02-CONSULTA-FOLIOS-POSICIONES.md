# MAE-02 — Consulta operativa de folios y posiciones

**Proyecto:** Gestor de Cursos de Posgrado  
**Versión de especificación:** 1.0  
**Fecha:** 2026-12-07  
**Estado:** IMPLEMENTADO, VALIDADO E INTEGRADO EN main mediante PR #14.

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
- La numeración correlativa de la persona pertenece al informe y es independiente del número físico de posición.
- Los folios y posiciones se muestran en su orden físico.
- La consulta no modifica libros, tomos, folios, posiciones, informes, personas ni asignaciones.
- No se permiten altas, ediciones, eliminaciones, anulaciones, reasignaciones ni reutilización de posiciones.
- El acceso estará protegido por la autenticación local existente.
- Toda la funcionalidad debe operar 100 % offline.

## 5. Comportamiento de navegación

1. La pantalla inicial de MAE-02 presenta los libros disponibles.
2. Al seleccionar un libro se muestran sus tomos.
3. Al seleccionar un tomo se muestran sus folios.
4. Al seleccionar un folio se visualizan sus 25 posiciones.
5. Al seleccionar una posición ocupada se abre o presenta su detalle.
6. Al seleccionar una posición libre se informa su estado sin habilitar acciones de edición.
7. El usuario puede regresar al nivel anterior y seleccionar otro elemento.

La presentación implementada utiliza la interfaz de navegación del registro físico y un panel de detalle. La forma visual puede evolucionar sin alterar el contenido ni las restricciones de esta especificación.

## 6. Criterios de aceptación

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

## 7. Pruebas previstas

### Backend
- Consultar libros, tomos, folios y posiciones con estructura completa.
- Verificar que la ocupación se deriva de las asignaciones reales.
- Consultar el detalle de posiciones ocupadas y comprobar sus relaciones con persona e informe.
- Consultar posiciones libres sin devolver datos asociados.
- Verificar autenticación y rechazo de acceso no autorizado.
- Comprobar que las consultas no modifican el estado de la base de datos.

### Frontend
- Navegación Libro → Tomo → Folio → Posición.
- Visualización de los estados ocupado y libre.
- Presentación correcta del detalle de una posición ocupada.
- Estado de posición libre sin información adicional.
- Manejo de errores y estados de carga/vacío de la consulta.

## 8. Archivos y áreas previstos

La implementación deberá revisar y, si corresponde, modificar:

- `backend/src/api/routes/physical_registry.py`
- `backend/src/services/physical_registry.py`
- Esquemas de respuesta API y pruebas backend relacionadas.
- Componentes, páginas, servicios y tipos del frontend que correspondan a la estructura real del repositorio.
- Pruebas frontend.
- Documentación de MAE-02 y el contexto del proyecto.

Los nombres concretos de archivos frontend y de esquemas se confirmarán inspeccionando el árbol real antes de implementar. Esta especificación no presupone rutas que aún no hayan sido verificadas.

## 9. Fuera del alcance

- Crear, editar o eliminar libros, tomos, folios o posiciones.
- Registrar o editar informes, profesores o cursistas.
- Anular informes o modificar asignaciones físicas.
- Reutilizar posiciones libres dentro de un folio que ya fue utilizado por un informe anterior.
- Mostrar carnés de identidad u otros datos personales no necesarios.
- Exportar o imprimir libros/folios.
- Incorporar el módulo de Cursos como área independiente.
- Crear módulos independientes de Profesores o Cursistas.

## 10. Implementación y validación

- API: GET /api/physical-registry/books y GET /api/physical-registry/positions/{position_id}.
- Frontend: navegación Libro → Tomo → Folio → Posición, estados ocupado/libre y panel de detalle.
- Validación CI: PR #14; backend y build frontend satisfactorios.
- Revisión local: el usuario confirmó que revisó la interfaz.
- Limitación pendiente de mejora: no se han incorporado todavía pruebas automatizadas de interacción del frontend; la compilación TypeScript/Vite no las sustituye.
- Merge commit: 21ff61fa0a96725774521b612e7cd77d4accd06e.

## 11. Plan de trabajo original (completado)

1. Aprobar esta especificación y registrar la decisión.
2. Inspeccionar las rutas, esquemas, componentes y pruebas existentes para concretar los archivos de implementación.
3. Implementar consultas backend y pruebas.
4. Implementar la interfaz de consulta y pruebas frontend.
5. Actualizar la documentación técnica y ejecutar las validaciones correspondientes.
6. Abrir PR para revisión del usuario.

La especificación y su implementación se integraron en main mediante PR #13 y PR #14. Cualquier ampliación futura requiere nueva aprobación expresa.
