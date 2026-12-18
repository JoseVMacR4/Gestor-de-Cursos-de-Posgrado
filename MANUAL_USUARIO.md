# Manual de usuario — Gestor de Actividades de Superación Profesional

En el acceso se identifica la Facultad de Ciencias Médicas «Mariana Grajales Cuello» y el Departamento de Investigación y Posgrado.

**Versión del documento:** 0.8  
**Fecha:** 18 de diciembre de 2026
**Funcionalidad documentada:** Consulta MAE-02 e importación de borradores CR-03 (INF-01)

## Índice

1. [Introducción](#1-introducción)
2. [Acceso a la aplicación](#2-acceso-a-la-aplicación)
3. [Consultar el registro físico](#3-consultar-el-registro-físico)
4. [Interpretar las posiciones](#4-interpretar-las-posiciones)
5. [Consultar el detalle de una posición](#5-consultar-el-detalle-de-una-posición)
6. [Problemas frecuentes](#6-problemas-frecuentes)
7. [Glosario](#7-glosario)
8. [Preguntas frecuentes](#8-preguntas-frecuentes)
9. [Versión y alcance del manual](#9-versión-y-alcance-del-manual)
10. [Importar un informe CR-03](#10-importar-un-informe-cr-03)

## 1. Introducción

El Gestor de Actividades de Superación Profesional permite consultar la organización física de los registros académicos. La consulta MAE-02 sigue la jerarquía **Libro → Tomo → Folio → Posición**.

Esta funcionalidad es de solo lectura. No permite crear, modificar, eliminar, anular, reasignar ni reutilizar posiciones.

## 2. Acceso a la aplicación

1. Inicia la aplicación local en el equipo.
2. En la pantalla de acceso, introduce el usuario y la contraseña configurados.
3. Pulsa **Entrar**.
4. Cuando se muestre la pantalla principal, selecciona la sección que deseas utilizar en la navegación superior.

La sección seleccionada se conserva al actualizar la página. También puedes utilizar los controles Atrás y Adelante del navegador para regresar o avanzar entre las secciones.

La aplicación utiliza la sesión local. Si la sesión no está disponible, vuelve a iniciar sesión.

## 3. Consultar el registro físico

1. Entra en **Registro físico**.
2. En el selector **Libro**, elige el año que deseas consultar.
3. En **Tomo**, selecciona el tomo correspondiente.
4. En **Folio**, selecciona el folio.
5. La pantalla mostrará las posiciones del folio seleccionado.

Cada tomo contiene 200 lados físicos, que corresponden a 100 folios numerados con anverso y vuelta. El anverso se muestra como «Folio N» y contiene las posiciones 1–25; la vuelta se muestra como «Folio N vuelta» y contiene las posiciones 26–50. Cada lado conserva 25 espacios físicos.

Si el registro no contiene libros, se mostrará un mensaje indicando que todavía no hay libros disponibles.

## 4. Interpretar las posiciones

Las posiciones se muestran en una cuadrícula numerada.

- **Ocupada:** tiene una asignación física asociada a una persona de un informe registrado.
- **Libre:** no tiene una asignación física y pertenece a un lado que todavía no se ha cerrado.
- **No disponible:** no tiene asignación, pero quedó cerrada porque un informe anterior terminó antes de completar ese lado. No puede reutilizarse.

La leyenda de la cuadrícula identifica los tres estados. Una posición libre muestra **Posición libre**; una cerrada muestra **Posición no disponible**. Ninguna de ellas muestra datos de personas ni de informes.

## 5. Consultar el detalle de una posición

1. Selecciona una posición marcada como **Ocupada**.
2. Espera a que aparezca el panel **Detalle de posición**.
3. Revisa los datos disponibles:
   - Nombre completo.
   - Tipo de persona: profesor o cursista.
   - Correlativo dentro del informe.
   - Título de la actividad o informe.
   - Curso académico.
   - Ubicación física completa: libro, tomo, folio, lado (anverso o vuelta) y posición visible.

Por protección de datos, esta consulta no muestra el carné de identidad ni otros datos personales que no sean necesarios para localizar el registro.

Para consultar otra ubicación, cambia el libro, tomo, folio o vuelta y selecciona otra posición.

## 6. Problemas frecuentes

| Situación | Qué hacer |
|---|---|
| No aparecen libros | Comprueba que existan libros en el registro local. Si acabas de iniciar la aplicación, puede que todavía no haya registros. |
| No se pueden cargar los libros | Comprueba que la aplicación siga abierta y que la sesión esté iniciada. Vuelve a entrar en la sección. |
| No se puede consultar una posición | Vuelve a seleccionar la posición. Si el problema continúa, reinicia la aplicación y vuelve a intentarlo. |
| Una posición aparece libre | El sistema no tiene una asignación y el lado todavía no está cerrado. La pantalla no permite ocuparla. |
| Una posición aparece no disponible | El remanente del lado se cerró al registrar un informe anterior. No puede reutilizarse y no equivale a una posición libre. |
| La sesión ha caducado o no es válida | Inicia sesión nuevamente con la cuenta local. |

## 7. Glosario

- **Libro:** registro anual que agrupa los tomos.
- **Tomo:** división física de un libro que contiene 200 lados (100 folios con anverso y vuelta).
- **Folio:** hoja numerada del 1 al 100, con anverso y vuelta.
- **Vuelta:** segundo lado del mismo folio, identificado como «Folio N vuelta».
- **Posición:** espacio numerado; 1–25 en el anverso y 26–50 en la vuelta.
- **Correlativo:** número de orden de una persona dentro de su informe.
- **Solo lectura:** modo de consulta que no permite modificar la información.

---

Este manual describe la consulta MAE-02 y la importación INF-01. El registro definitivo de informes se documentará cuando se implemente INF-02.


## 8. Preguntas frecuentes

**¿Puedo crear o borrar un libro, tomo, folio o posición desde esta pantalla?**

No. El registro físico se inicializa automáticamente y la consulta MAE-02 es de solo lectura. No hay controles para crear, editar, borrar, anular ni reasignar posiciones.

**¿Por qué una posición aparece como no disponible?**

Porque el informe anterior terminó en ese lado antes de ocupar todas sus posiciones. El remanente queda cerrado para conservar la distribución física y no se puede reutilizar.

**¿La aplicación necesita Internet para consultar el registro?**

El funcionamiento normal aprobado es local y offline. La interfaz no debe depender de servicios remotos ni de recursos CDN.

**¿Puedo acceder si olvido la contraseña y el código de recuperación?**

El procedimiento de mantenimiento para la pérdida simultánea de ambos elementos no está definido como una opción de usuario. No intentes modificar directamente la base de datos; solicita asistencia de mantenimiento del proyecto.

## 9. Versión y alcance del manual

- Versión del documento: 0.5.
- Fecha: 16 de diciembre de 2026.
- Funcionalidad documentada: autenticación local, consulta del registro físico MAE-02 e importación de borradores CR-03 (INF-01).
- El registro definitivo de informes, los respaldos y los certificados se documentarán cuando sus respectivos flujos estén implementados y validados.
- Las capturas de pantalla se añadirán cuando se disponga de capturas verificadas de la versión integrada. No se incluyen imágenes ilustrativas que puedan confundirse con la interfaz real.


## 10. Importar y administrar informes CR-03

### Qué hace

Permite cargar un documento CR-03 oficial en formato `.docx` o en el formato heredado `.doc`, revisar los datos reconocidos, corregirlos y conservarlos como informe pendiente. La importación se procesa en el equipo local y no asigna posiciones físicas.

### Importar un documento

1. Inicia sesión en la aplicación.
2. En la navegación principal, selecciona **Informes**.
3. En el panel **Importar informe CR-03**, selecciona el archivo `.doc` o `.docx`, o arrástralo al área de carga.
4. Comprueba que el nombre completo del archivo aparezca en el selector. Para convertir archivos `.doc`, debe estar instalado LibreOffice Writer en el equipo; la conversión se realiza localmente, sin Internet.
5. Pulsa **Analizar documento**.
6. Revisa los datos generales, profesores y cursistas.

Los datos generales se presentan en este orden: título; curso académico, tipo y nivel; CEMS, sede y dictamen; horas impartidas, créditos y participantes; y, por último, las fechas.
7. Corrige los campos marcados en rojo y atiende las observaciones del análisis.
8. Pulsa **Guardar como pendiente** para conservar el informe aunque todavía falten datos o correcciones. El pendiente mostrará en el listado cuántas correcciones quedan.
9. Cuando todos los datos estén completos y válidos, pulsa **Registrar** para asignar el informe al Libro del año vigente y crear sus ubicaciones físicas.

Los créditos generales de los cursistas se calculan automáticamente a partir de las horas totales. Los créditos de cada profesor se toman del CR-03 y pueden editarse. El número de participantes se calcula contando las filas reales de cursistas. No se impone un máximo de 30 filas. Los números de Libro y Folio impresos no se importan como asignaciones físicas.

### Revisar y editar un pendiente

1. En **Listado de informes**, selecciona la pestaña **Pendientes**.
2. Localiza el informe y pulsa **Abrir y editar**.
3. Revisa los datos y corrige los campos necesarios.
4. Las relaciones de profesores y cursistas se muestran en páginas de hasta 25 filas.
5. Pulsa **Guardar como pendiente** para conservar las correcciones, aunque todavía falten datos.
6. Pulsa **Registrar** cuando no queden correcciones. La aplicación validará nuevamente los datos y asignará las posiciones físicas.

Al abrir un informe, la aplicación cambia a una vista exclusiva de trabajo: oculta la navegación principal, el resumen, el importador y los listados. Así puedes concentrarte en revisar y editar el documento sin abrir otro informe por accidente.

Para regresar al listado y al importador, utiliza **Salir de revisión** o **Cerrar informe** desde el encabezado. Si existen cambios sin guardar, la aplicación solicitará confirmación antes de descartarlos.

### Eliminar un pendiente

1. Comprueba que el informe esté en la pestaña **Pendientes**.
2. Pulsa **Eliminar** junto al informe.
3. Confirma la operación.

Solo se pueden eliminar informes que continúen en estado pendiente y no tengan asignaciones físicas. Los informes registrados no se pueden eliminar.

### Consultar informes registrados

1. En **Listado de informes**, selecciona la pestaña **Registrados**.
2. Localiza el informe y pulsa **Consultar**.
3. La consulta muestra sus datos, fecha de registro y asignaciones físicas.

Los informes registrados se presentan en modo de solo lectura desde esta pantalla. La ubicación física incluye libro, tomo, folio, anverso/vuelta y posición visible.

### Créditos automáticos

Cada 30 horas completas de actividad equivalen a un crédito para los cursistas. El sistema calcula esos créditos a partir de las horas totales y no redondea hacia arriba: 29 horas equivalen a 0 créditos, 30 a 1 y 59 a 1. Los créditos de los profesores se importan del CR-03 y pueden editarse; no se calculan automáticamente.

Los carnés de identidad deben tener exactamente 11 dígitos. Se almacenan como texto para conservar posibles ceros al inicio.

### Reglas importantes

- El archivo debe ser `.doc` o `.docx` y corresponder al modelo CR-03 reconocido.
- Los documentos `.doc` se convierten localmente con LibreOffice Writer. Durante el desarrollo, la aplicación lo busca en el PATH o en las ubicaciones habituales; también puede indicarse su ejecutable mediante `GESTOR_LIBREOFFICE_PATH`.
- Las 30 filas del documento modelo no constituyen un límite. Se aceptan más profesores y cursistas.
- Debe existir al menos un profesor principal.
- Cada profesor y cursista debe tener un carné válido de 11 dígitos.
- El número de participantes se calcula contando los cursistas.
- Los créditos de los cursistas se calculan automáticamente a razón de un crédito por cada 30 horas completas; los créditos de profesores se conservan según el CR-03 y son editables.
- La fecha de inicio no puede ser posterior al día actual ni posterior a la fecha de terminación. La fecha de terminación debe ser anterior al día actual.
- Para registrar es obligatorio completar el nombre del Vice Director Docente de la Institución Sede.
- El curso académico admite un año de cuatro cifras (por ejemplo, 2025) o dos años consecutivos separados por un guion (por ejemplo, 2025-2026).
- Los borradores no tienen libro, tomo, folio ni posiciones físicas asignadas.
- Un informe registrado no se puede eliminar ni devolver al estado pendiente.

### Problemas frecuentes

| Situación | Qué hacer |
|---|---|
| El archivo no se reconoce | Comprueba que sea `.doc` o `.docx` y que corresponda al modelo CR-03. El parser reconoce variaciones de espacios, tildes y rótulos habituales, pero no sustituye la revisión del documento. |
| No se puede abrir un `.doc` | Comprueba que LibreOffice Writer esté instalado y que su ejecutable sea localizable. La conversión no requiere Internet. |
| Aparecen campos en rojo | Comprueba el mensaje del resumen superior y corrige el campo señalado. |
| El carné no se acepta | Introduce exactamente 11 dígitos, sin espacios ni guiones. |
| Los créditos no coinciden con el documento | Revisa las horas; el sistema calcula únicamente bloques completos de 30 horas. |
| No puedes seleccionar otro archivo | Cierra primero el informe que está abierto. |
| No puedes eliminar un informe | Comprueba que siga pendiente y no tenga asignaciones físicas. |
| Un pendiente no muestra posiciones | Es el comportamiento esperado. Las posiciones se asignan en el registro definitivo. |
