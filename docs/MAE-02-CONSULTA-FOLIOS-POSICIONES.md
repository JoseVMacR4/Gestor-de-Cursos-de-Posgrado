# MAE-02 — Consulta operativa de folios y posiciones

**Proyecto:** Gestor de Cursos de Posgrado  
**Versión de especificación:** 1.1  
**Fecha:** 2026-12-18  
**Estado:** Consulta de solo lectura implementada; ajuste a folio/vuelta y posiciones cerradas en validación en la rama feature/mae-01-folio-vuelta-closure.

## 1. Objetivo

Permitir consultar visualmente la estructura física del registro anual —libros, tomos, folios, vueltas y posiciones— y conocer qué persona e informe ocupan una posición determinada. La funcionalidad es exclusivamente de consulta.

## 2. Alcance funcional

1. Mostrar los libros disponibles, identificados por su año.
2. Permitir seleccionar un libro y consultar sus tomos.
3. Permitir seleccionar un tomo y recorrer sus 200 lados físicos, agrupados como 100 folios con anverso y vuelta.
4. Mostrar las 25 posiciones de cada lado.
5. Diferenciar las posiciones ocupadas, libres y cerradas/no disponibles.
6. Al consultar una posición ocupada, mostrar los datos de referencia de la persona y del informe al que pertenece.
7. Permitir volver entre niveles de navegación sin perder la coherencia de la selección.

La interfaz mantiene la jerarquía **Libro → Tomo → Folio / vuelta → Posición**. No se introducen nuevas entidades persistentes para representar la vuelta: se conserva el orden físico existente de 200 lados.

## 3. Representación de la estructura

### 3.1 Folios y vueltas

Cada tomo contiene 100 folios numerados, cada uno con dos lados físicos:

- Folio 1: posiciones 1–25.
- Folio 1 vuelta: posiciones 26–50.
- Folio 2: posiciones 1–25.
- Folio 2 vuelta: posiciones 26–50.
- ... hasta Folio 100 y Folio 100 vuelta.

En la base de datos, el número físico interno del lado se mantiene entre 1 y 200: los impares representan el anverso y los pares la vuelta. La interfaz utiliza el identificador del lado para diferenciar los dos elementos que comparten el mismo número de folio.

### 3.2 Estados de posición

- **Ocupada:** tiene una asignación física asociada a una persona de un informe registrado.
- **Libre:** no tiene asignación y pertenece a un lado que todavía no se ha cerrado.
- **No disponible:** no tiene asignación, pero quedó fuera de uso cuando se registró un informe que terminó antes de completar ese lado. No puede reutilizarse.

El detalle de una posición cerrada no muestra persona ni informe, porque no tiene una asignación asociada.

## 4. Información que se mostrará

### 4.1 En la vista de estructura

- Libro: año.
- Tomo: número dentro del libro.
- Folio: número del 1 al 100.
- Lado: anverso o vuelta.
- Posición: 1–25 en el anverso y 26–50 en la vuelta.
- Estado: ocupada, libre o no disponible.

### 4.2 Detalle de una posición ocupada

Al seleccionar una posición ocupada se mostrará:

- Nombre completo de la persona.
- Tipo de persona: profesor o cursista.
- Número correlativo que tiene dentro de su informe.
- Título de la actividad/informe.
- Curso académico del informe.
- Ubicación física completa: libro (año), tomo, folio, lado y posición.

No se mostrarán el carné de identidad ni otros datos personales que no sean necesarios para identificar la asignación. Las posiciones libres y cerradas solo mostrarán su estado, sin datos de persona o informe.

## 5. Reglas de negocio y restricciones

- Los datos deben reflejar la ocupación real almacenada en SQLite.
- Se conservan 200 lados físicos por tomo y 25 espacios internos por lado; equivalen a 100 folios numerados con anverso y vuelta y 5.000 posiciones por tomo.
- La numeración visible del anverso es 1–25; la de la vuelta es 26–50.
- La secuencia interna de personas pertenece al informe y continúa sin reiniciarse al cambiar de lado. No sustituye al número físico visible.
- Cada informe comienza en el siguiente lado físico posterior al último lado que utilizó el informe anterior.
- Las posiciones sobrantes del último lado de un informe quedan cerradas/no disponibles. Nunca se muestran como libres ni se reutilizan.
- La consulta no modifica libros, tomos, folios, posiciones, informes, personas ni asignaciones.
- No se permiten altas, ediciones, eliminaciones, anulaciones ni reasignaciones desde MAE-02.
- El acceso estará protegido por la autenticación local existente.
- Toda la funcionalidad opera 100 % offline.

## 6. Comportamiento de navegación

1. La pantalla presenta los libros disponibles.
2. Al seleccionar un libro se muestran sus tomos.
3. Al seleccionar un tomo se muestran los lados en orden físico: Folio 1, Folio 1 vuelta, Folio 2, Folio 2 vuelta, etc.
4. Al seleccionar un lado se visualizan sus 25 posiciones con la numeración visible correspondiente.
5. Al seleccionar una posición ocupada se presenta su detalle permitido.
6. Al seleccionar una posición libre o no disponible se informa su estado, sin habilitar acciones de edición.
7. El usuario puede seleccionar otro libro, tomo o lado.

## 7. Criterios de aceptación

- [x] Se listan los libros disponibles y se puede seleccionar cada uno.
- [x] Se muestran los tomos correspondientes al libro seleccionado.
- [x] Cada tomo contiene 200 lados físicos, presentados como 100 folios y sus vueltas.
- [x] Cada lado presenta exactamente 25 posiciones.
- [x] Folio N muestra 1–25 y Folio N vuelta muestra 26–50.
- [x] La consulta diferencia los estados ocupada, libre y no disponible.
- [x] El cierre de posiciones sobrantes se deriva de un estado persistido y no de una inferencia visual.
- [x] El detalle de una posición ocupada identifica persona, tipo, correlativo, informe, curso académico y ubicación completa.
- [x] El detalle no expone el carné de identidad ni datos personales innecesarios.
- [x] Una posición libre o cerrada no muestra datos de persona o informe.
- [x] Las consultas requieren una sesión autenticada.
- [x] Ninguna operación de MAE-02 altera los datos persistidos.
- [x] La funcionalidad funciona sin conexión a Internet.

## 8. Pruebas

### Backend

- Inicialización idempotente y generación de 200 lados / 5.000 posiciones.
- Representación de Folio 1 y Folio 1 vuelta, con numeración visible 1–25 y 26–50.
- Detalle de una posición del anverso y una posición de la vuelta.
- Diferenciación entre posición libre y posición cerrada.
- Registro de informes con distribución continua a través de los lados físicos.
- Cierre del remanente al terminar un informe y comienzo del siguiente en el lado posterior.
- Migración de bases existentes para cerrar los remanentes históricos sin recrear identificadores.

### Frontend

- Selección diferenciada de Folio N y Folio N vuelta.
- Presentación de posiciones 1–25 y 26–50.
- Leyenda y estilos separados para ocupada, libre y no disponible.
- Consulta del detalle y mensaje de estado para una posición cerrada.
- Navegación, estados de carga, vacío y error.

## 9. Archivos implementados

- backend/src/api/routes/physical_registry.py
- backend/src/services/physical_registry.py
- backend/src/services/report_service.py
- backend/src/models/folio.py
- backend/src/models/folio_slot.py
- backend/migrations/0008_close_unused_folio_slots.py
- frontend/src/App.tsx
- frontend/src/styles.css
- tests/backend/test_physical_registry.py
- tests/backend/test_report_service.py
- frontend/src/test/app.test.tsx

## 10. Fuera del alcance

- Crear, editar o eliminar libros, tomos, folios o posiciones.
- Registrar o editar informes, profesores o cursistas desde MAE-02.
- Anular informes o modificar asignaciones físicas.
- Reutilizar posiciones cerradas.
- Mostrar carnés de identidad u otros datos personales no necesarios.
- Exportar o imprimir libros/folios.
- Incorporar el módulo de Cursos como área independiente.
- Crear módulos independientes de Profesores o Cursistas.

## 11. Implementación e integración

La consulta continúa siendo de solo lectura. La asignación y el cierre de posiciones se realizan en el servicio de registro definitivo, no desde MAE-02. La migración 0008 preserva la estructura física e infiere el cierre histórico a partir de las asignaciones ya existentes.

El ajuste se encuentra en feature/mae-01-folio-vuelta-closure; no se considera integrado hasta que las validaciones de GitHub Actions terminen correctamente y se fusione su PR.
