# API local

**Versión del documento:** 1.0  
**Actualizado:** 7 de diciembre de 2026  
**Ámbito:** API local de consulta del Gestor de Cursos de Posgrado.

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
