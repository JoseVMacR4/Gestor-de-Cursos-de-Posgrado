# Manual de usuario — Gestor de Cursos de Posgrado

**Versión del documento:** 0.2  
**Fecha:** 7 de diciembre de 2026  
**Funcionalidad documentada:** Consulta del registro físico (MAE-02)

## Índice

8. [Preguntas frecuentes](#8-preguntas-frecuentes)
9. [Versión y alcance del manual](#9-versión-y-alcance-del-manual)

1. [Introducción](#1-introducción)
2. [Acceso a la aplicación](#2-acceso-a-la-aplicación)
3. [Consultar el registro físico](#3-consultar-el-registro-físico)
4. [Interpretar las posiciones](#4-interpretar-las-posiciones)
5. [Consultar el detalle de una posición](#5-consultar-el-detalle-de-una-posición)
6. [Problemas frecuentes](#6-problemas-frecuentes)
7. [Glosario](#7-glosario)

## 1. Introducción

El Gestor de Cursos de Posgrado permite consultar la organización física de los registros académicos. La consulta MAE-02 sigue la jerarquía **Libro → Tomo → Folio → Posición**.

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

Este manual describe la consulta MAE-02. Las pantallas y los procedimientos de otras funcionalidades se documentarán cuando estén implementados y validados.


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

- Versión del documento: 0.2.
- Fecha: 7 de diciembre de 2026.
- Funcionalidad documentada: autenticación local y consulta del registro físico MAE-02.
- Las secciones de informes, respaldos y certificados se incorporarán cuando esas funciones estén implementadas y validadas.
- Las capturas de pantalla se añadirán cuando se disponga de capturas verificadas de la versión integrada. No se incluyen imágenes ilustrativas que puedan confundirse con la interfaz real.
