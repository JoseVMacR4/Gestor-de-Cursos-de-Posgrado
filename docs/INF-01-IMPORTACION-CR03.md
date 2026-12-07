# INF-01 — Importación del Informe Final CR-03

## Objetivo

Permitir seleccionar un informe CR-03 en formato DOCX, extraer sus datos, revisarlos y corregirlos antes de guardarlos como borrador. La importación no registra el informe ni asigna posiciones físicas.

## Documento oficial

La referencia es el archivo oficial CR-03 de dos páginas:

- Primera tabla: encabezado institucional, datos generales, profesores que impartieron la actividad y visto bueno del Vice Director Docente de la Institución Sede.
- Segunda tabla: relación de cursistas con evaluación satisfactoria y certificación del coordinador o profesor principal.
- El modelo muestra 30 filas en cada relación. Este número es una muestra visual y no limita la cantidad de profesores ni de cursistas que el sistema puede importar.
- Las tablas contienen celdas combinadas. La extracción reconoce rótulos y encabezados, no depende exclusivamente de índices de celdas fijos.

## Datos generales

| Rótulo CR-03 | Campo del modelo |
|---|---|
| Curso académico | `Report.academic_year` |
| Dictamen | `Report.ruling` |
| Tipo de actividad | `Report.activity_type` |
| Título | `Report.title` |
| CEMS que ejecutó | `Report.executing_cems` |
| Sede | `Report.venue` |
| Nivel ejecución | `Report.execution_level` |
| No. de horas impartidas | `Report.teaching_hours` |
| Fecha inicio | `Report.start_date` |
| Fecha terminación | `Report.end_date` |
| No. créditos a otorgar a los cursistas | `Report.student_credits` |
| No. participantes | Se calcula contando los cursistas importados |

Los campos Libro No. y Folio No. impresos en el DOCX no se aceptan como asignación física. El libro se asociará durante el registro definitivo y las ubicaciones se generarán mediante el servicio físico existente.

## Profesores

Se extraen número de fila, nombres y apellidos, carné de identidad, horas impartidas y créditos otorgados. Se conserva el orden de la tabla. El primer profesor es el profesor principal. Para persistir el borrador, cada profesor debe tener los datos exigidos por el modelo y el servicio de registro.

## Cursistas

Se extraen número de fila, nombres y apellidos, carné de identidad, procedencia, nota y especialidad. El conteo de participantes se deriva de las filas de cursistas identificadas. El correlativo interno del informe se construye de forma continua: primero profesores y después cursistas. La numeración visual de cada tabla puede comenzar en 1 de forma independiente.

## Visto bueno y certificación

El nombre del Vice Director Docente se puede extraer del área de visto bueno cuando está escrito como texto. Las firmas no se consideran imágenes válidas ni se importan como referencias automáticamente. El coordinador o profesor principal se deriva del primer profesor, de acuerdo con el modelo de datos existente.

## Flujo

1. El usuario selecciona un DOCX.
2. La API valida la extensión, el tamaño y la estructura del archivo.
3. El analizador reconoce las dos tablas y devuelve los datos extraídos con advertencias.
4. El usuario revisa y corrige los valores.
5. El usuario guarda el resultado como borrador.
6. El borrador queda en estado `DRAFT`, sin libro asociado y sin asignaciones físicas.
7. El usuario puede recuperar un borrador guardado, corregirlo y actualizarlo mientras siga en estado `DRAFT`.
8. El registro definitivo se realizará en INF-02 mediante el servicio transaccional existente.

## Validaciones y límites

- Solo DOCX; tamaño máximo inicial de 10 MB.
- Se rechazan documentos dañados o que no correspondan a la estructura CR-03 reconocida.
- No existe límite de 30 personas; se leen todas las filas pobladas de ambas tablas.
- Las filas incompletas se devuelven con advertencias para su corrección antes de guardar.
- Se exige al menos un profesor para guardar el borrador.
- Se conservan los campos académicos obligatorios de cada tipo de persona.
- Se verifica el orden de fechas cuando ambas están presentes.
- No se confía en el número de participantes declarado: se utiliza el conteo real de cursistas.
- No se importan Libro, Tomo, Folio ni Posición como valores asignables.
- Las operaciones de importación y consulta requieren autenticación local.
- El procesamiento se realiza localmente con python-docx; no se envían documentos a servicios externos.

## API

| Método | Ruta | Función |
|---|---|---|
| POST | `/api/reports/import/preview` | Analizar un DOCX y devolver datos preliminares sin persistir |
| POST | `/api/reports/drafts` | Guardar los datos revisados como borrador |
| GET | `/api/reports/drafts` | Consultar los borradores existentes |
| GET | `/api/reports/drafts/{report_id}` | Recuperar el contenido completo de un borrador |\n| PUT | `/api/reports/drafts/{report_id}` | Actualizar un borrador sin asignaciones físicas |

## Pruebas de aceptación

- Reconocimiento de datos generales y encabezados de ambas tablas.
- Extracción de profesores y cursistas.
- Más de 30 profesores y más de 30 cursistas sin truncamiento.
- Rechazo de archivos no DOCX, dañados o con estructura no reconocida.
- Autenticación obligatoria en los endpoints.
- La vista previa no crea registros ni asignaciones.
- El borrador queda en estado DRAFT, sin libro ni asignaciones físicas.
- Se conserva el orden global de profesores y cursistas.
- El listado de borradores no expone datos personales.
- Recuperación y actualización de borradores en estado DRAFT.
- Un informe registrado no se puede recuperar ni actualizar como borrador.
- Validación automática mediante GitHub Actions.

## Fuera del alcance de INF-01

- Registro definitivo y asignación física (INF-02).
- Generación o edición de documentos PDF.
- Gestión independiente de profesores o cursistas.
- Incorporación de servicios cloud, OCR remoto o dependencias de Internet durante el uso.
