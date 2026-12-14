# SYS-01 — Modelo de datos

**Proyecto:** Gestor de Cursos de Posgrado  
**Requerimiento:** SYS-01 — Database Modeling  
**Versión del diseño:** 1.0  
**Fecha:** 2026-12-14  
**Estado:** Implementado y validado mediante CI; regla de numeración impresa aclarada el 2026-12-14.

## 1. Objetivo

Definir el modelo de persistencia de la aplicación utilizando SQLite 3 y SQLAlchemy 2.0+, garantizando la integridad de los registros académicos y su correspondencia con los libros físicos.

La regla de numeración impresa fue actualizada el 2026-12-14: el número visible junto a cada persona es su posición física 1..25 dentro del folio y se reinicia en cada folio. `sequence_number` permanece como secuencia interna del informe y no cambia.

El modelo contempla:
- Usuarios locales.
- Libros, tomos, folios y posiciones físicas.
- Informes finales CR-03.
- Profesores y cursistas de cada informe.
- Asignaciones físicas de personas.
- Visto bueno y firmas.

## 2. Reglas de negocio

### 2.1 Estructura física

- Un libro corresponde a un año.
- Un libro contiene uno o varios tomos.
- Cada tomo contiene exactamente 200 folios.
- Cada folio contiene exactamente 25 posiciones físicas.
- Cada tomo tiene una capacidad de 5.000 posiciones.
- La creación de un tomo genera automáticamente sus 200 folios y sus 5.000 posiciones.
- Los folios y posiciones se numeran desde 1 dentro de su contenedor.

### 2.2 Asignación de informes

- Cada persona de un informe consume una posición física.
- Se incluyen tanto profesores como cursistas.
- Cada informe comienza en la posición física 1 del primer folio que no haya sido utilizado por un informe anterior.
- Las personas de un mismo informe ocupan posiciones consecutivas.
- Al completar las 25 posiciones de un folio, el informe continúa en el siguiente folio.
- Al cambiar de folio, la posición física vuelve a 1.
- La secuencia interna del informe continúa sin reiniciarse al pasar de folio; es un dato de orden y no se imprime como número de posición.
- El siguiente informe comienza en el folio posterior al último folio utilizado por el informe anterior.
- Los espacios sobrantes del último folio de un informe quedan vacíos y nunca se reutilizan.
- Si se agota un tomo, se genera el siguiente tomo del mismo libro.
- Un informe puede ocupar varios folios y, si fuera necesario, varios tomos.

### 2.3 Numeraciones independientes

Existen tres referencias distintas:

1. **Secuencia interna del informe:** orden de cada profesor/cursista dentro del informe. Comienza en 1 y continúa entre folios; se conserva en `report_persons.sequence_number` y no es el número impreso.
2. **Número de folio:** número del folio dentro del tomo, del 1 al 200.
3. **Posición física / número impreso:** número de la posición dentro del folio, del 1 al 25. Es el único número de posición que se imprime junto a cada persona.

La secuencia interna se reinicia para cada informe.  
La posición física y su número impreso se reinician en cada folio (1..25).  
El número de folio se reinicia en cada tomo.

Ejemplo: la persona con secuencia interna 26 puede estar en el folio 2, posición física 1; en la impresión debe aparecer con el número **1**, nunca con el número 26.

### 2.4 Orden de personas

- Primero se registran los profesores.
- El primer profesor es el profesor principal.
- Después se registran los cursistas.
- La secuencia interna abarca a todas las personas y mantiene su orden dentro del informe; no determina el número impreso.
- La cantidad de profesores y cursistas no tiene un límite fijo.
- El número de participantes del CR-03 cuenta exclusivamente a los cursistas.

### 2.5 Encabezado del informe

- El encabezado aparece solamente en el primer folio del informe.
- Los folios siguientes muestran la continuación de las personas sin repetir el encabezado.
- La ubicación del encabezado se determina mediante la primera persona asignada al informe.

### 2.6 Registro y edición

Los informes tienen dos estados:

- `DRAFT`: en preparación.
- `REGISTERED`: registro definitivo.

Antes del registro se pueden completar y corregir los datos y las personas.

Después del registro:
- El informe no se puede borrar ni anular.
- No se puede modificar su asignación física.
- No se puede cambiar el orden ni la numeración de las personas.
- No se pueden agregar ni eliminar personas.
- Solo se puede modificar el título del curso y los campos personales autorizados de profesores y cursistas.

Campos personales editables:
- Nombres y apellidos.
- Carné de identidad.
- Procedencia de cursistas.
- Especialidad de cursistas.

Los datos académicos, fechas, notas, horas y créditos quedan protegidos.

## 3. Entidades y tablas

### 3.1 `users`

Almacena las cuentas locales.

| Campo | Tipo | Restricción |
|---|---|---|
| id | INTEGER | PK |
| username | TEXT | NOT NULL, UNIQUE |
| password_hash | TEXT | NOT NULL |
| is_active | BOOLEAN | NOT NULL |
| created_at | DATETIME | NOT NULL |
| last_login_at | DATETIME | NULL |

Las contraseñas se almacenan exclusivamente mediante hash seguro. Nunca se guardan contraseñas en texto plano.

### 3.2 `books`

Representa los libros anuales.

| Campo | Tipo | Restricción |
|---|---|---|
| id | INTEGER | PK |
| year | INTEGER | NOT NULL, UNIQUE |
| created_at | DATETIME | NOT NULL |

Un libro corresponde a un único año.

### 3.3 `volumes`

Representa los tomos de cada libro.

| Campo | Tipo | Restricción |
|---|---|---|
| id | INTEGER | PK |
| book_id | INTEGER | FK → books.id |
| volume_number | INTEGER | NOT NULL |
| created_at | DATETIME | NOT NULL |

Restricción única: `(book_id, volume_number)`.

La generación de un tomo debe crear sus 200 folios y las 25 posiciones de cada folio dentro de una operación atómica.

### 3.4 `folios`

Representa las cuartillas físicas.

| Campo | Tipo | Restricción |
|---|---|---|
| id | INTEGER | PK |
| volume_id | INTEGER | FK → volumes.id |
| folio_number | INTEGER | NOT NULL |

Restricción única: `(volume_id, folio_number)`.

Los números válidos van del 1 al 200.

### 3.5 `folio_slots`

Representa las 25 posiciones físicas de cada folio.

| Campo | Tipo | Restricción |
|---|---|---|
| id | INTEGER | PK |
| folio_id | INTEGER | FK → folios.id |
| slot_number | INTEGER | NOT NULL |

Restricción única: `(folio_id, slot_number)`.

Los números válidos van del 1 al 25.

La ocupación se determina mediante la existencia de una asignación en `folio_entries`. No se duplica con un campo `occupied`.

### 3.6 `reports`

Almacena los datos generales del informe CR-03.

| Campo | Tipo | Restricción |
|---|---|---|
| id | INTEGER | PK |
| book_id | INTEGER | FK → books.id |
| academic_year | TEXT | NOT NULL |
| activity_type | TEXT | NOT NULL |
| title | TEXT | NOT NULL |
| executing_cems | TEXT | NOT NULL |
| venue | TEXT | NOT NULL |
| execution_level | TEXT | NOT NULL |
| teaching_hours | NUMERIC | NOT NULL |
| start_date | DATE | NOT NULL |
| end_date | DATE | NOT NULL |
| student_credits | NUMERIC | NOT NULL |
| ruling | TEXT | NOT NULL |
| status | TEXT | NOT NULL |
| registered_at | DATETIME | NULL |
| created_at | DATETIME | NOT NULL |

El campo `academic_year` representa el curso académico del CR-03 y no debe confundirse con el año del libro.

El número de participantes no se almacena como dato independiente: se calcula contando las personas de tipo `STUDENT` asociadas al informe.

El folio inicial y la posición inicial se obtienen de la asignación física de la primera persona del informe (`sequence_number = 1`).

Valores permitidos para `status`:
- `DRAFT`
- `REGISTERED`

El título es editable después del registro. Los demás campos generales quedan protegidos.

### 3.7 `report_persons`

Almacena profesores y cursistas asociados a cada informe.

| Campo | Tipo | Restricción |
|---|---|---|
| id | INTEGER | PK |
| report_id | INTEGER | FK → reports.id |
| person_type | TEXT | NOT NULL |
| sequence_number | INTEGER | NOT NULL |
| full_name | TEXT | NOT NULL |
| identity_card | TEXT | NOT NULL |
| teaching_hours | NUMERIC | NULL |
| credits_awarded | NUMERIC | NULL |
| origin | TEXT | NULL |
| grade | TEXT | NULL |
| specialty | TEXT | NULL |

Valores permitidos para `person_type`:
- `PROFESSOR`
- `STUDENT`

Restricción única: `(report_id, sequence_number)`.

`sequence_number` representa la secuencia interna de orden de la persona dentro del informe. Comienza en 1 y continúa entre folios. No se imprime como número de posición; para imprimir se utiliza `folio_slots.slot_number` (1..25).

Para profesores se utilizan `teaching_hours` y `credits_awarded`.  
Para cursistas se utilizan `origin`, `grade` y `specialty`.

Los campos que no correspondan al tipo de persona deben quedar nulos.

La primera persona del informe debe ser un profesor y será el profesor principal. Los profesores deben preceder a los cursistas.

No existe un límite fijo de registros por informe.

### 3.8 `folio_entries`

Relaciona cada persona con su posición física.

| Campo | Tipo | Restricción |
|---|---|---|
| id | INTEGER | PK |
| report_id | INTEGER | FK → reports.id |
| report_person_id | INTEGER | FK → report_persons.id |
| folio_slot_id | INTEGER | FK → folio_slots.id |

Restricciones únicas:
- `report_person_id`
- `folio_slot_id`

Cada persona registrada ocupa exactamente una posición física. Una posición física no puede asignarse a más de una persona.

La secuencia interna se obtiene de `report_persons.sequence_number`. El número de posición impreso se obtiene exclusivamente de `folio_slots.slot_number` (1..25), y el folio de `folios.folio_number`.

La relación debe comprobar que la persona y la asignación pertenecen al mismo informe.

### 3.9 `report_approvals`

Almacena los datos del visto bueno y las firmas.

| Campo | Tipo | Restricción |
|---|---|---|
| id | INTEGER | PK |
| report_id | INTEGER | FK → reports.id, UNIQUE |
| vice_director_name | TEXT | NULL |
| vice_director_signature_ref | TEXT | NULL |
| coordinator_signature_ref | TEXT | NULL |

El coordinador o profesor principal corresponde al primer profesor del informe. Su nombre no se duplica en esta tabla.

Las referencias de firma identificarán archivos almacenados localmente. El formato y mecanismo definitivo de captura de firmas se resolverán en el requerimiento correspondiente.

## 4. Relaciones

- `books` 1:N `volumes`.
- `volumes` 1:N `folios`.
- `folios` 1:N `folio_slots`.
- `books` 1:N `reports`.
- `reports` 1:N `report_persons`.
- `reports` 1:N `folio_entries`.
- `report_persons` 1:1 `folio_entries`.
- `folio_slots` 0:1 `folio_entries`.
- `reports` 0:1 `report_approvals`.

Las claves foráneas deben estar habilitadas en cada conexión SQLite.

## 5. Proceso de asignación física

El registro definitivo de un informe debe ejecutarse en una única transacción.

1. Validar los datos generales y las personas.
2. Validar que exista al menos un profesor.
3. Verificar que el primer profesor sea el profesor principal.
4. Ordenar profesores primero y cursistas después.
5. Asignar `sequence_number` desde 1 hasta el total de personas.
6. Buscar el primer folio que no haya sido utilizado por un informe anterior.
7. Comenzar en la posición física 1 de ese folio.
8. Crear una asignación para cada persona.
9. Al completar 25 posiciones, continuar en el siguiente folio.
10. Al cambiar de folio, reiniciar la posición física y el número impreso en 1..25; la secuencia interna del informe continúa sin reiniciarse.
11. Si se agotan los folios del tomo, generar el siguiente tomo y continuar.
12. Marcar el informe como `REGISTERED` y guardar la fecha de registro.

Si cualquier paso falla, toda la transacción debe revertirse.

La selección del siguiente folio debe considerar el último folio utilizado por informes registrados. No se deben reutilizar espacios sobrantes.

La operación debe protegerse frente a registros simultáneos para evitar asignaciones duplicadas.

## 6. Ejemplo de numeración y asignación

Informe A: 48 personas.

| Secuencia interna | Folio | Número impreso (posición física) |
|---:|---:|---:|
| 1 | 1 | 1 |
| 25 | 1 | 25 |
| 26 | 2 | 1 |
| 48 | 2 | 23 |

Las posiciones 24 y 25 del folio 2 quedan vacías.

Informe B: 10 personas.

| Secuencia interna | Folio | Número impreso (posición física) |
|---:|---:|---:|
| 1 | 3 | 1 |
| 10 | 3 | 10 |

La secuencia interna vuelve a 1 para el nuevo informe. La numeración impresa también comienza en 1 en cada folio, sin superar 25. Las posiciones físicas sobrantes del folio 2 no se reutilizan.

## 7. Restricciones e integridad

### 7.1 Restricciones SQL

- Claves primarias en todas las tablas.
- Claves foráneas con integridad referencial.
- Año único por libro.
- Número de tomo único dentro de cada libro.
- Número de folio único dentro de cada tomo.
- Posición única dentro de cada folio.
- Una posición física no puede asignarse dos veces.
- Una persona no puede tener dos asignaciones.
- La secuencia interna no puede repetirse dentro del mismo informe.
- Tipo de persona limitado a `PROFESSOR` o `STUDENT`.
- Estado del informe limitado a `DRAFT` o `REGISTERED`.
- Números de folio entre 1 y 200.
- Posiciones físicas entre 1 y 25.
- Secuencias internas mayores que cero.

### 7.2 Validaciones de servicio

Las siguientes reglas requieren validaciones transaccionales del backend, porque involucran varias filas o tablas:

- Cada tomo debe tener exactamente 200 folios.
- Cada folio debe tener exactamente 25 posiciones.
- Cada informe registrado debe tener al menos un profesor.
- El primer profesor debe ser el profesor principal.
- Los profesores deben preceder a los cursistas.
- Cada persona de un informe registrado debe tener una asignación.
- Las personas y asignaciones deben pertenecer al mismo informe.
- La posición asignada debe pertenecer al libro del informe.
- Un informe debe comenzar en la posición física 1.
- Los folios utilizados por informes distintos no se solapan.
- Los espacios sobrantes no se reutilizan.
- El número de participantes coincide con el total de cursistas.

### 7.3 Protección de informes registrados

La protección está implementada mediante triggers SQLite incorporados en la migración 3 (`0003_protect_registered_reports.py`). El servicio de registro guarda primero las asignaciones físicas y cambia el informe a `REGISTERED` al final de la transacción, para que las inserciones legítimas ocurran mientras el informe sigue en borrador.

Un informe `REGISTERED`:
- No se elimina ni se anula.
- No cambia de libro, curso académico, actividad, sede, horas, fechas, créditos, dictamen, estado ni fecha de registro.
- Solo permite modificar su título.
- No admite altas ni bajas de profesores o cursistas.
- Permite modificar nombres y carnés; para cursistas también procedencia y especialidad.
- No permite modificar notas, horas, créditos, tipo de persona, orden ni correlativo.
- No permite insertar, modificar ni eliminar sus asignaciones físicas.
- Protege los folios, posiciones y tomos que contienen asignaciones de informes registrados, así como el año del libro cuando tiene informes registrados.

La protección se aplica en la base de datos mediante triggers SQLite. No se añadieron operaciones CRUD ni protecciones para `report_approvals`, que quedaron fuera del alcance implementado.

## 8. Consultas derivadas

### Cantidad de participantes

Contar `report_persons` donde:
- `report_id` corresponde al informe.
- `person_type = 'STUDENT'`.

### Ubicación de una persona

Obtener:
- Secuencia interna: `report_persons.sequence_number`.
- Número impreso (1..25): `folio_slots.slot_number`.
- Folio: `folios.folio_number`.
- Tomo: `volumes.volume_number`.

### Ubicación inicial del informe

La ubicación inicial se obtiene de la asignación de la persona con `sequence_number = 1`.

## 9. Exportación e impresión futura

La base de datos conservará la estructura necesaria para reconstruir el libro físico.

La exportación de un tomo deberá:
- Generar una cuartilla por folio.
- Representar 25 posiciones por cuartilla.
- Imprimir el encabezado solamente en el primer folio de cada informe.
- Imprimir en cada folio las posiciones 1..25; reiniciar en 1 al comenzar el folio siguiente y nunca imprimir 26 o un valor superior.
- Mantener la secuencia interna de las personas únicamente como referencia de orden; no utilizarla como número impreso.
- Mantener en blanco las posiciones no utilizadas.
- Conservar los folios vacíos.
- Mantener el orden físico de los tomos y folios.

La plantilla visual definitiva y el proceso PDF se implementarán en los requerimientos de exportación correspondientes.

## 10. Consideraciones técnicas SQLite

- Habilitar `PRAGMA foreign_keys = ON` en cada conexión.
- Mantener las operaciones de registro dentro de transacciones.
- Utilizar bloqueo de escritura apropiado para la asignación concurrente.
- Evitar duplicidad entre datos derivados y almacenados.
- Centralizar la creación de tomos, folios y posiciones en servicios.
- Verificar la integridad física del esquema mediante pruebas.

## 11. Validación de SYS-01

La implementación de SYS-01 fue validada mediante GitHub Actions.

**Resultado de la última ejecución:**
- Workflow: `validate-sys-01.yml`.
- Ejecución: `46488609620`.
- Estado: SUCCESS.
- Pruebas automatizadas: 43 aprobadas.
- Pruebas fallidas: 0.
- Verificación de sintaxis Python: correcta.
- Instalación de dependencias del entorno de CI: correcta.

La validación incluye los modelos, las migraciones, la creación de la estructura física, las asignaciones de personas a informes y las protecciones de los informes registrados.

[Consultar ejecución de CI](https://github.com/JoseVMacR4/Gestor-de-Cursos-de-Posgrado/actions/runs/46488609620)

La validación confirma el estado de SYS-01 en el entorno de CI. No implica que la interfaz de usuario, la API completa o la aplicación de escritorio estén implementadas.

## 12. Fuera del alcance de SYS-01

Este documento define el modelo de persistencia y registra su implementación. No incluye:

- Interfaz de usuario.
- API REST.
- Importación de documentos DOCX.
- Generación de PDF.
- Captura digital de firmas.
- Copias de seguridad.
- Empaquetado de la aplicación.

Estos elementos se desarrollarán en sus requerimientos correspondientes.
