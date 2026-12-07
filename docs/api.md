# API local

**Versión del documento:** 1.0  
**Actualizado:** 7 de diciembre de 2026  
**Ámbito:** API local de consulta del registro físico e importación/gestión de borradores de informes.

La API funciona en el equipo local y requiere una sesión autenticada para las operaciones protegidas. Las respuestas de registro físico son de solo lectura.

## Registro físico

### Consultar libros y estructura física

- **Método:** `GET`
- **Ruta:** `/api/physical-registry/books`
- **Autenticación:** requerida mediante la sesión local.

Devuelve libros ordenados por año, sus tomos, los folios de cada tomo y las posiciones de cada folio. Cada posición incluye su identificador, número y estado de ocupación. El identificador permite solicitar su detalle.

Ejemplo de posición dentro de la respuesta:

```json
{
  "id": 125,
  "number": 1,
  "occupied": true
}
```

### Consultar el detalle de una posición

- **Método:** `GET`
- **Ruta:** `/api/physical-registry/positions/{position_id}`
- **Parámetro de ruta:** `position_id`, identificador entero de la posición física.
- **Autenticación:** requerida mediante la sesión local.

Una posición libre devuelve exclusivamente su identificador y estado:

```json
{
  "id": 126,
  "occupied": false
}
```

Una posición ocupada devuelve los datos operativos necesarios para identificar la asignación, sin incluir el carné de identidad ni otros datos personales no necesarios:

```json
{
  "id": 125,
  "occupied": true,
  "person": {
    "full_name": "Nombre de ejemplo",
    "type": "PROFESSOR",
    "sequence_number": 1
  },
  "report": {
    "title": "Actividad de ejemplo",
    "academic_year": "2026"
  },
  "location": {
    "book_year": 2026,
    "volume_number": 1,
    "folio_number": 1,
    "position_number": 1
  }
}
```

Valores de `person.type`:
- `PROFESSOR`: profesor.
- `STUDENT`: cursista.

### Códigos de respuesta

| Código | Significado |
|---|---|
| `200` | Consulta realizada correctamente. |
| `401` | No existe una sesión autenticada válida. |
| `404` | El identificador de posición no existe. |

Estas rutas no permiten crear, editar, eliminar, anular, reasignar ni reutilizar posiciones. Una posición libre no revela información de personas o informes.


## Estado del servidor

### Comprobar disponibilidad local

- **Método:** GET
- **Ruta:** /api/health
- **Autenticación:** no requerida.
- **Respuesta correcta:**

~~~json
{
  "status": "ok"
}
~~~

Este endpoint confirma que FastAPI está respondiendo. No garantiza por sí solo que todos los módulos funcionales estén disponibles.

## Autenticación local

Las rutas de autenticación documentadas e implementadas se describen en [docs/SYS-03-SEGURIDAD.md](SYS-03-SEGURIDAD.md). Incluyen estado, configuración inicial, inicio y cierre de sesión, recuperación y cambio de contraseña. Las rutas protegidas requieren una sesión local válida.

## Importación CR-03 e informes

Todas las rutas siguientes requieren una sesión local autenticada.

### Analizar documento CR-03

- **Método:** POST
- **Ruta:** `/api/reports/import/preview`
- **Contenido:** `multipart/form-data`, campo `document` con un archivo `.docx`.
- **Límite:** 10 MB.
- **Respuesta:** formato reconocido, datos generales, profesores, cursistas, aprobación y advertencias.
- **Persistencia:** ninguna; la vista previa no crea informes ni asignaciones físicas.
- **Errores:** `401` si falta autenticación, `415` si la extensión no es DOCX y `422` si el archivo o la estructura CR-03 no se reconocen.

### Guardar borrador revisado

- **Método:** POST
- **Ruta:** `/api/reports/drafts`
- **Contenido:** JSON con los datos generales corregidos, al menos un profesor, los cursistas y el nombre del Vice Director Docente si está disponible.
- **Respuesta:** identificador del borrador, estado `DRAFT`, cantidades de profesores/cursistas y `physical_assignments_created: 0`.
- **Persistencia:** el borrador no se asocia a un libro y no crea posiciones físicas.
- **Validación:** se exige al menos un profesor; cada profesor debe tener nombre, carné, horas y créditos; cada cursista debe tener nombre, carné, procedencia, nota y especialidad.

### Consultar borradores

- **Método:** GET
- **Ruta:** `/api/reports/drafts`
- **Respuesta:** listado de borradores con título, curso académico, estado y cantidades. No devuelve carnés ni datos personales de las personas.

### Recuperar un borrador

- **Método:** GET
- **Ruta:** `/api/reports/drafts/{report_id}`
- **Respuesta:** datos generales, profesores, cursistas y visto bueno del borrador indicado. Requiere que el informe siga en estado `DRAFT`.
- **Errores:** `401` si falta autenticación y `404` si no existe un borrador con ese identificador.

### Actualizar un borrador

- **Método:** PUT
- **Ruta:** `/api/reports/drafts/{report_id}`
- **Contenido:** el mismo contrato JSON utilizado para guardar un borrador.
- **Respuesta:** identificador, estado y cantidades actualizadas; siempre devuelve `physical_assignments_created: 0`.
- **Restricción:** solo permite actualizar informes en estado `DRAFT`; no modifica libros ni asignaciones físicas.
- **Errores:** `401` si falta autenticación, `404` si no existe el informe y `409` si ya fue registrado definitivamente.

La numeración interna del informe se guarda de forma continua: primero profesores y después cursistas. El número de participantes se deriva de la cantidad de cursistas. Los campos Libro No. y Folio No. del DOCX no se importan como asignaciones.

## Alcance y limitaciones

- Las rutas de MAE-02 son exclusivamente de consulta.
- No existe API CRUD para mantener manualmente libros, tomos, folios o posiciones.
- INF-01 incorpora importación CR-03 y creación/consulta de borradores; el registro definitivo y la asignación física corresponden a INF-02.
- No se importan imágenes de firmas como referencias de firma válidas.
- La API no debe exponerse fuera de 127.0.0.1 ni depender de servicios remotos.
