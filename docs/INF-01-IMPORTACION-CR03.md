# INF-01 — Importación y gestión de informes CR-03

## Objetivo

Importar documentos CR-03 en formato DOCX o en el formato heredado DOC, extraer sus datos, permitir su revisión y corrección, conservar informes pendientes, y consultar informes que ya estén registrados. INF-01 no ejecuta el registro físico definitivo.

## Estados de los informes

| Estado interno | Estado visible | Operaciones disponibles |
|---|---|---|
| `DRAFT` | Pendiente | Abrir, editar, actualizar y eliminar si no tiene asignaciones físicas |
| `REGISTERED` | Registrado | Consultar datos y ubicaciones físicas; no eliminar desde INF-01 |

El modelo de datos utiliza los estados existentes. No se agrega un tercer estado para el flujo de revisión.

## Documento CR-03

Se admiten archivos `.docx` y `.doc`. El formato `.docx` se analiza directamente con `python-docx`; el formato `.doc` se convierte temporalmente a `.docx` mediante LibreOffice Writer instalado localmente y después pasa por el mismo parser. La conversión no envía el archivo a servicios externos ni necesita Internet. En desarrollo, LibreOffice se detecta mediante `PATH`, las ubicaciones habituales o la variable `GESTOR_LIBREOFFICE_PATH`.

La referencia es el documento oficial de dos tablas:

- La primera tabla incluye los datos generales, la relación de profesores y el visto bueno.
- La segunda tabla contiene la relación de cursistas con evaluación satisfactoria.
- Las 30 filas del modelo son una referencia de impresión, no un límite de profesores o cursistas.
- El parser identifica las tablas por sus rótulos de sección y busca sus encabezados sin depender exclusivamente de una posición fija.
- Se reconocen variantes habituales de espacios, tildes, rótulos de fecha y nombres de columna. Las celdas combinadas se normalizan para evitar duplicar texto.

## Datos generales

El formulario se distribuye en cinco filas: título a todo lo ancho; curso académico, tipo de actividad y nivel de ejecución; CEMS, sede y dictamen; horas impartidas, créditos y participantes; y las dos fechas en la última fila. Los avisos de validación de campos se muestran en el resumen de correcciones; las observaciones de importación se reservan para incidencias adicionales del análisis, sin repetir errores ya señalados.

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
| No. créditos a otorgar a los cursistas | `Report.student_credits` (calculado a partir de las horas impartidas) |
| No. participantes | `Report.participants_count` (cantidad de cursistas detectados) |

Los campos Libro No. y Folio No. impresos en el DOCX no se aceptan como asignaciones físicas. El libro y las ubicaciones se asocian durante el registro definitivo.

## Créditos

- Los créditos de la actividad se calculan automáticamente: se otorga un crédito por cada treinta horas completas impartidas.
- Los créditos de cada profesor se toman del valor declarado en el CR-03 y pueden editarse durante la revisión.
- Solo los créditos generales de los cursistas se calculan automáticamente a partir de las horas totales.
- Las horas y los créditos se almacenan como valores numéricos y se muestran sin ceros decimales innecesarios.

## Profesores

Se extraen número de fila, nombres y apellidos, carné y horas impartidas. Los créditos se importan del documento CR-03 y pueden corregirse manualmente. El primer profesor es el principal. Se conserva el orden de profesores antes de los cursistas.

## Cursistas

Se extraen número de fila, nombres y apellidos, carné, procedencia, nota y especialidad. El campo «No. participantes» se calcula automáticamente contando las filas reales de cursistas detectadas en el documento. Las notas admitidas son 3, 4 o 5. El correlativo interno de personas continúa entre profesores y cursistas; la posición impresa de cada folio sigue siendo independiente y corresponde a la regla de INF-01/MAE.

## Validaciones

- Carné de identidad: exactamente 11 dígitos numéricos; se conserva como texto para mantener ceros iniciales.
- Horas: valor numérico igual o mayor que cero.
- Créditos de cursistas: se calculan automáticamente a razón de un crédito por cada treinta horas completas. Créditos de profesores: se importan del CR-03 y son editables; deben ser numéricos y no negativos.
- Participantes: se calculan automáticamente contando las filas de cursistas detectadas.
- Curso académico: un año de cuatro cifras o dos años consecutivos separados por guion (por ejemplo, 2025 o 2025-2026).
- Notas: únicamente se admiten los valores 3, 4 y 5.
- Fechas: formato ISO interno; la fecha de inicio no puede ser posterior al día actual ni posterior a la fecha de terminación. La fecha de terminación no puede ser igual o posterior al día actual.
- Para guardar como pendiente se exige al menos un profesor, un cursista y todos los datos generales de la parte superior; los campos individuales de las filas pueden quedar pendientes de corrección.
- El análisis del documento se rechaza si no se detecta al menos un profesor y un cursista con datos; las filas vacías de la plantilla no se convierten en personas.
- Antes de registrar se exige que las filas de profesores y cursistas tengan sus datos obligatorios completos y que esté informado el Vice Director Docente de la Institución Sede.
- Los errores asociados a campos se muestran en el resumen superior y los controles afectados se marcan en rojo. La marca se retira cuando el dato pasa la validación.
- El parser conserva advertencias de extracción como observaciones separadas de la validación editable.

## Navegación y vista de edición

- La sección seleccionada se conserva en el parámetro `section` de la URL; al refrescar, la aplicación restaura esa sección y el historial del navegador permite regresar o avanzar entre secciones.
- Al abrir un informe pendiente o registrado, la interfaz cambia a una vista de trabajo exclusiva. Se ocultan la navegación principal, el resumen, el importador y los listados para evitar distracciones y cambios accidentales de contexto.
- La vista exclusiva mantiene los controles del informe y ofrece acciones para cerrar o salir de la revisión. Al regresar se recuperan el importador y los listados.
- Los botones deshabilitados muestran el cursor de acción no disponible, no un indicador de espera. El cursor de espera queda reservado para operaciones realmente en curso.

## Flujo de trabajo

1. El usuario selecciona un archivo `.doc` o `.docx`, o lo arrastra hasta la zona de carga.
2. La API valida extensión y tamaño (máximo 10 MB).
3. Si el archivo es `.doc`, el backend lo convierte en un directorio temporal aislado, usando un perfil exclusivo y un tiempo máximo de conversión; después analiza el DOCX resultante. Si falta LibreOffice, la API informa que se necesita instalarlo localmente.
4. El usuario revisa los datos importados y corrige lo necesario. No se impone un máximo de 30 profesores o cursistas; las relaciones se muestran en páginas de hasta 25 filas.
5. **Guardar como pendiente** exige los datos generales y al menos un profesor y un cursista; permite conservar filas de personas con campos por corregir y no crea asignaciones físicas.
6. El listado de pendientes muestra la cantidad de correcciones que faltan en cada informe.
7. Al continuar la revisión se pueden editar los datos generales y los créditos declarados de cada profesor.
8. **Registrar** solo está disponible como acción cuando no quedan correcciones. El backend vuelve a validar los datos, asocia el libro del año vigente y asigna las posiciones físicas dentro de una transacción.
9. El usuario puede recuperar y actualizar un pendiente mientras siga en ese estado.
10. Solo puede existir un informe activo en la pantalla de revisión. Para volver al listado se utiliza **Salir de revisión**.
11. El usuario puede eliminar un pendiente únicamente si no tiene asignaciones físicas.
12. Los informes registrados se consultan desde la pestaña Registrados, en modo de solo lectura, incluyendo sus ubicaciones físicas.

## Seguridad de eliminación

El endpoint de eliminación comprueba el estado y la ausencia de asignaciones físicas en el backend. Personas, visto bueno e informe se eliminan dentro de una transacción. Cualquier fallo revierte la operación. Los informes `REGISTERED` continúan protegidos por las restricciones SQLite existentes.

## API

| Método | Ruta | Función |
|---|---|---|
| POST | `/api/reports/import/preview` | Analizar DOC/DOCX y devolver una vista previa sin persistir |
| POST | `/api/reports/drafts` | Crear informe pendiente, incluso incompleto |
| POST | `/api/reports/drafts/{report_id}/register` | Validar y registrar el informe, asignando posiciones físicas |
| GET | `/api/reports/drafts` | Consultar informes pendientes |
| GET | `/api/reports/drafts/{report_id}` | Recuperar un pendiente completo |
| PUT | `/api/reports/drafts/{report_id}` | Actualizar un pendiente |
| DELETE | `/api/reports/drafts/{report_id}` | Eliminar de forma segura un pendiente sin asignaciones |
| GET | `/api/reports/registered` | Consultar resúmenes de informes registrados y sus ubicaciones inicial/final |
| GET | `/api/reports/registered/{report_id}` | Consultar datos y asignaciones físicas de un informe registrado |

Todas las rutas requieren autenticación local.

## Límites y funcionamiento

- Se admiten `.doc` y `.docx`; ambos deben corresponder al modelo CR-03 reconocido.
- Tamaño máximo de archivo recibido: 10 MB.
- El parser utiliza `python-docx`; los archivos `.doc` requieren LibreOffice Writer para la conversión local a DOCX.
- Si no se encuentra LibreOffice, la vista previa `.doc` devuelve un error que indica que el conversor local no está disponible y no guarda datos.
- No se envían documentos a servicios externos.
- Para el ejecutable final de Windows, SYS-05 deberá incluir una instalación local de LibreOffice junto a la aplicación o configurar `GESTOR_LIBREOFFICE_PATH`.
- La importación no crea asignaciones físicas.
- Los listados no exponen carnés de identidad ni otros datos personales.
- La pantalla permite 25 filas por página y no limita el total de personas.

## Pruebas de aceptación

- Extracción de datos generales, profesores y cursistas.
- Reconocimiento de encabezados con variantes habituales.
- Lectura de filas adicionales y de más de 30 personas.
- Validación de estructura DOCX, tamaño y formato.
- Conversión local real de DOC a DOCX y análisis de un CR-03 heredado mediante LibreOffice Writer.
- Respuesta controlada cuando LibreOffice no está instalado o la conversión no puede completarse.
- Cálculo de créditos en límites de 30 horas.
- Validación del carné de 11 dígitos.
- Creación y actualización de pendientes sin asignaciones físicas.
- Listado separado de pendientes y registrados.
- Consulta de un informe registrado con sus ubicaciones.
- Eliminación de pendientes con dependencias dentro de una transacción.
- Rechazo del borrado de informes registrados o con asignaciones.
- Bloqueo de otra importación mientras existe una revisión activa.
- Navegación paginada para relaciones extensas.
- Validación automatizada con GitHub Actions.

## Fuera del alcance de INF-01

- La gestión de libros, tomos y posiciones fuera del flujo de registro del informe. La acción **Registrar** de esta pantalla reutiliza el servicio transaccional de registro físico existente.
- Edición de datos académicos de informes registrados.
- Generación o edición de documentos PDF.
- Gestión independiente de profesores o cursistas.
- Servicios cloud, OCR remoto o dependencias de Internet durante el uso.
