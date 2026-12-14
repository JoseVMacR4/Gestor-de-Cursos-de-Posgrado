# Manual de usuario — Gestor de Actividades de Superación Profesional

En el acceso se identifica la Facultad de Ciencias Médicas «Mariana Grajales Cuello» y el Departamento de Investigación y Posgrado.

**Versión del documento:** 0.3  
**Fecha:** 14 de diciembre de 2026  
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
4. Cuando se muestre la pantalla principal, selecciona **Registro físico** en la navegación superior.

La aplicación utiliza la sesión local. Si la sesión no está disponible, vuelve a iniciar sesión.

## 3. Consultar el registro físico

1. Entra en **Registro físico**.
2. En el selector **Libro**, elige el año que deseas consultar.
3. En **Tomo**, selecciona el tomo correspondiente.
4. En **Folio**, selecciona el folio.
5. La pantalla mostrará las posiciones del folio seleccionado.

Cada tomo contiene 200 folios y cada folio representa 25 posiciones físicas. La pantalla presenta las posiciones existentes en los datos del registro; no crea datos de ejemplo.

Si el registro no contiene libros, se mostrará un mensaje indicando que todavía no hay libros disponibles.

## 4. Interpretar las posiciones

Las posiciones se muestran en una cuadrícula numerada.

- **Ocupada:** tiene una asignación física asociada a una persona de un informe registrado.
- **Libre:** no tiene una asignación física.

La leyenda de la cuadrícula identifica ambos estados. Seleccionar una posición libre solo muestra el mensaje **Posición libre**. No se muestran datos de personas ni de informes para una posición libre.

## 5. Consultar el detalle de una posición

1. Selecciona una posición marcada como **Ocupada**.
2. Espera a que aparezca el panel **Detalle de posición**.
3. Revisa los datos disponibles:
   - Nombre completo.
   - Tipo de persona: profesor o cursista.
   - Correlativo dentro del informe.
   - Título de la actividad o informe.
   - Curso académico.
   - Ubicación física completa: libro, tomo, folio y posición.

Por protección de datos, esta consulta no muestra el carné de identidad ni otros datos personales que no sean necesarios para localizar el registro.

Para consultar otra ubicación, cambia el libro, tomo o folio y selecciona otra posición.

## 6. Problemas frecuentes

| Situación | Qué hacer |
|---|---|
| No aparecen libros | Comprueba que existan libros en el registro local. Si acabas de iniciar la aplicación, puede que todavía no haya registros. |
| No se pueden cargar los libros | Comprueba que la aplicación siga abierta y que la sesión esté iniciada. Vuelve a entrar en la sección. |
| No se puede consultar una posición | Vuelve a seleccionar la posición. Si el problema continúa, reinicia la aplicación y vuelve a intentarlo. |
| Una posición aparece libre | El sistema no tiene una asignación asociada a esa posición; la pantalla no permite ocuparla. |
| La sesión ha caducado o no es válida | Inicia sesión nuevamente con la cuenta local. |

## 7. Glosario

- **Libro:** registro anual que agrupa los tomos.
- **Tomo:** división física de un libro que contiene 200 folios.
- **Folio:** hoja del registro físico que contiene 25 posiciones.
- **Posición:** espacio numerado dentro de un folio.
- **Correlativo:** número de orden de una persona dentro de su informe.
- **Solo lectura:** modo de consulta que no permite modificar la información.

---

Este manual describe la consulta MAE-02 y la importación INF-01. El registro definitivo de informes se documentará cuando se implemente INF-02.


## 8. Preguntas frecuentes

**¿Puedo crear o borrar un libro, tomo, folio o posición desde esta pantalla?**

No. El registro físico se inicializa automáticamente y la consulta MAE-02 es de solo lectura. No hay controles para crear, editar, borrar, anular ni reasignar posiciones.

**¿Por qué una posición libre no muestra información?**

Porque no tiene una asignación física asociada. La aplicación no debe mostrar datos de personas o informes para una posición libre.

**¿La aplicación necesita Internet para consultar el registro?**

El funcionamiento normal aprobado es local y offline. La interfaz no debe depender de servicios remotos ni de recursos CDN.

**¿Puedo acceder si olvido la contraseña y el código de recuperación?**

El procedimiento de mantenimiento para la pérdida simultánea de ambos elementos no está definido como una opción de usuario. No intentes modificar directamente la base de datos; solicita asistencia de mantenimiento del proyecto.

## 9. Versión y alcance del manual

- Versión del documento: 0.3.
- Fecha: 10 de diciembre de 2026.
- Funcionalidad documentada: autenticación local, consulta del registro físico MAE-02 e importación de borradores CR-03 (INF-01).
- El registro definitivo de informes, los respaldos y los certificados se documentarán cuando sus respectivos flujos estén implementados y validados.
- Las capturas de pantalla se añadirán cuando se disponga de capturas verificadas de la versión integrada. No se incluyen imágenes ilustrativas que puedan confundirse con la interfaz real.


## 10. Importar un informe CR-03

### Qué hace

Permite cargar un documento CR-03 oficial en formato DOCX, revisar los datos que el sistema reconoce, corregirlos y guardarlos como borrador. La importación se procesa en el equipo local.

### Cuándo usarlo

Utiliza esta opción cuando tengas un informe final CR-03 y necesites preparar sus datos para el registro definitivo posterior.

### Paso a paso

1. Inicia sesión en la aplicación.
2. En la navegación superior, selecciona **Informes**.
3. En **Documento CR-03 (.docx)**, selecciona el archivo oficial desde tu equipo o arrástralo hasta la zona de carga.
4. Pulsa **Analizar documento**.
5. Revisa los datos generales que aparecen en pantalla.
6. Comprueba la relación de profesores y la relación de cursistas con evaluación satisfactoria.
7. Revisa las advertencias y completa los campos que estén vacíos o no se hayan podido interpretar.
8. Verifica el nombre del Vice Director Docente en el apartado de visto bueno.
9. Pulsa **Guardar como borrador**.
10. Comprueba que el borrador aparece en la lista **Borradores guardados**.

El sistema calcula el número de participantes a partir de la cantidad de cursistas identificados. Los números de Libro y Folio impresos en el documento no se importan como asignaciones físicas.

### Recuperar y corregir un borrador

1. En **Borradores guardados**, localiza el informe.
2. Pulsa **Abrir y editar**.
3. Corrige los datos que necesites.
4. Pulsa **Actualizar borrador**.

Los borradores pueden recuperarse y corregirse mientras no hayan sido registrados definitivamente.

### Resultado esperado

El informe queda guardado con estado de borrador. No se crea una asignación física, no se ocupa ninguna posición y no se reserva un folio. El registro definitivo se realizará en la funcionalidad INF-02 cuando esté disponible.

### Reglas importantes

- El archivo debe ser DOCX y corresponder al modelo CR-03 reconocido.
- El modelo oficial muestra 30 espacios para profesores y 30 para cursistas, pero **30 no es un límite**. El sistema acepta todas las filas pobladas del documento.
- Debe existir al menos un profesor. El primero se considera profesor principal.
- Cada profesor debe tener nombre, carné de identidad, horas impartidas y créditos.
- Cada cursista debe tener nombre, carné de identidad, procedencia, nota y especialidad.
- El número de participantes se calcula contando los cursistas.
- El nombre del coordinador o profesor principal se deriva del primer profesor.
- Las firmas no se importan automáticamente como referencias válidas.
- Los borradores no tienen libro, folio ni posiciones físicas asignadas.

### Problemas frecuentes

| Situación | Qué hacer |
|---|---|
| El archivo no se reconoce | Comprueba que sea DOCX y que corresponda al modelo oficial CR-03. |
| Aparecen advertencias | Revisa los campos indicados y corrígelos antes de guardar. |
| Falta un profesor | Añade o completa al menos un profesor y verifica que sea el principal. |
| Falta información de un cursista | Completa nombre, carné, procedencia, nota y especialidad. |
| El número de participantes no coincide | Comprueba las filas de cursistas; el sistema utiliza el conteo identificado. |
| No se puede guardar | Completa los datos obligatorios de profesores y cursistas y revisa las fechas. |
| El borrador no tiene posiciones físicas | Es el comportamiento esperado. Las posiciones se asignan durante el registro definitivo en INF-02. |
