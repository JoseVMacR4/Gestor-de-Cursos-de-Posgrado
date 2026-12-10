# Estrategia de pruebas frontend

**Estado:** infraestructura base, pruebas de componentes, integración frontend/API con MSW y pruebas E2E con Playwright implementadas y validadas en GitHub Actions.  
**Fecha:** 10 de diciembre de 2026.  
**Ámbito:** frontend React + TypeScript + Vite del Gestor de Cursos de Posgrado.

## 1. Situación actual verificada

El frontend utiliza React, TypeScript y Vite. Vitest, React Testing Library, user-event y jsdom están instalados como dependencias exclusivas de desarrollo. El workflow dedicado de GitHub Actions ejecuta instalación reproducible, pruebas y compilación.

MSW 2.15.0 y Playwright Test 1.56.1 están instalados exclusivamente como dependencias de desarrollo. MSW intercepta solicitudes en Node/jsdom y Playwright ejecuta Chromium contra Vite local con API simulada; no se requiere backend real.

Situación de los comandos:

- `npm test` ejecuta las pruebas unitarias y de interacción frontend.
- `npm run build` comprueba compilación y tipado TypeScript.
- Las pruebas backend no sustituyen las pruebas de presentación ni los estados de React.
- La suite frontend no requiere servicios externos y no se incorpora al runtime de producción.

## 2. Niveles de prueba propuestos

| Nivel | Herramienta propuesta | Objetivo |
|---|---|---|
| Unitarias | Vitest | Funciones de formato, normalización, validación y utilidades sin renderizar componentes. |
| Componentes | Vitest + React Testing Library | Renderizar componentes y verificar lo que ve y hace el usuario. |
| Interacción | React Testing Library + user-event | Simular clics, escritura, selección, teclado y confirmaciones. |
| Integración frontend/API | Vitest + MSW | Simular respuestas HTTP, errores, latencia, sesión no válida y datos vacíos sin depender de un backend compartido. |
| Extremo a extremo (E2E) | Playwright Test + Chromium | Ejecutar recorridos completos en navegador real contra Vite local y respuestas API simuladas. |

## 3. Cobertura funcional

### 3.0 Cobertura automatizada actualmente implementada

La suite `frontend/src/test/app.test.tsx` cubre los flujos siguientes mediante React Testing Library y respuestas HTTP simuladas:

- Configuración inicial y creación de cuenta, incluida la confirmación de contraseña.
- Inicio de sesión correcto y respuesta de credenciales incorrectas.
- Apertura del formulario de recuperación y validación de contraseñas coincidentes.
- Cierre de sesión y reintento cuando falla la comprobación inicial de sesión.
- Navegación entre Inicio, Registro físico y Configuración.
- Estados vacío y error al cargar libros del registro físico.
- Selección de libro, tomo y folio.
- Consulta de detalle de una posición ocupada y estado de una posición libre, sin mostrar datos personales innecesarios.
- Ausencia de acciones de modificación en la consulta física.
- Validación y cambio correcto de contraseña.

La prueba `smoke.test.tsx` verifica además que la infraestructura renderiza un componente y simula una interacción. En la rama `feature/ui-modern-fluid`, la suite contiene 29 casos: 21 pruebas de los flujos de acceso, navegación y registro físico, 1 prueba de humo y 7 pruebas de importación/revisión CR-03.

Los casos de esta suite son pruebas de interfaz con API simulada; no equivalen a pruebas E2E en navegador ni validan el backend real.

### 3.1 Integración frontend/API implementada con MSW

MSW 2.15.0 se utiliza exclusivamente en pruebas Node/jsdom. Los handlers interceptan las rutas HTTP reales utilizadas por la interfaz y devuelven respuestas controladas, sin sustituir directamente `fetch`.

Escenarios cubiertos por los handlers:
- Respuestas correctas de estado de sesión, login, configuración inicial, recuperación, cierre/cambio de contraseña y consulta del registro físico.
- Error HTTP 401 al autenticar credenciales.
- Error HTTP 500 al cargar el registro físico.
- Estado vacío del registro físico.
- Respuesta 503 inicial al comprobar la sesión y recuperación mediante reintento.
- Rutas no simuladas tratadas como error por la configuración `onUnhandledRequest: "error"`.

Los handlers son datos ficticios de prueba. MSW y sus dependencias permanecen en `devDependencies`; no se importan desde el código de producción ni se incluyen en el runtime offline.

### 3.2 Importación CR-03 (INF-01)

El archivo `frontend/src/test/report-import.test.tsx` cubre:
- Selección del DOCX y presentación de los datos extraídos.
- Carga del documento mediante arrastre, con estado visual activo y selección del archivo.
- Corrección de los datos generales antes de guardar.
- Guardado como borrador y verificación de que la solicitud no incluye asignación física.
- Presentación de más de 30 profesores y más de 30 cursistas.
- Bloqueo del guardado cuando faltan datos obligatorios de una persona.
- Presentación de errores devueltos por la API para documentos no compatibles.
- Recuperación de un borrador guardado, corrección de sus datos y actualización mediante PUT.
- Estados de espera al cargar el listado y al abrir un borrador, incluido el bloqueo temporal de la acción duplicada.
- Presentación de la fecha de creación del borrador en formato local legible.
- Nombre accesible de cada acción de borrador, con identificación del informe y estado dinámico mientras se abre.

Los endpoints de borradores y vista previa se simulan con MSW. Los datos utilizados son sintéticos y no incluyen información personal real.

### Cobertura funcional adicional prevista

#### Acceso y sesión (SYS-03)

- Mostrar la configuración inicial cuando no existe una cuenta.
- Validar campos obligatorios y contraseña mínima de 8 caracteres.
- Mostrar el código de recuperación en el flujo inicial y exigir confirmación de guardado.
- Permitir inicio y cierre de sesión.
- Mostrar errores de credenciales, bloqueo temporal y sesión no válida sin exponer información sensible.
- Verificar que el frontend no persiste contraseñas ni tokens en localStorage o sessionStorage.

#### Consulta del registro físico (MAE-02)

- Cargar libros y mostrar estados de carga, vacío y error.
- Seleccionar libro y mostrar sus tomos.
- Seleccionar tomo y mostrar folios.
- Seleccionar folio y representar 25 posiciones.
- Mostrar el porcentaje y la cantidad de posiciones ocupadas del folio seleccionado; el recorrido E2E comprueba la barra y su etiqueta accesible.
- Diferenciar visualmente posiciones ocupadas y libres sin depender exclusivamente del color.
- Abrir detalle de posición ocupada y presentar los campos permitidos.
- Mostrar únicamente el estado para una posición libre.
- No presentar carné de identidad ni datos personales innecesarios.
- Mantener navegación coherente al cambiar libro, tomo, folio y selección.
- Ante HTTP 401, gestionar el estado de sesión de forma clara.
- Comprobar que la interfaz no ofrece acciones de alta, edición, eliminación o reasignación del registro físico.

#### Accesibilidad y robustez

- Controles interactivos accesibles por teclado.
- Etiquetas asociadas a campos.
- Estados de foco visibles y enlace para saltar al contenido principal.
- Controles principales con áreas táctiles adecuadas en móvil.
- Mensajes de error comprensibles y asociados al control correspondiente.
- No depender únicamente del color para comunicar ocupado/libre.
- Evitar errores de consola durante los recorridos cubiertos.

## 4. Simulación de API

MSW se propone para interceptar solicitudes HTTP durante pruebas de integración frontend. Los escenarios deben cubrir:

- Respuesta correcta con libros, tomos, folios y posiciones.
- Respuesta vacía.
- Error HTTP 401 por sesión ausente o caducada.
- Error HTTP 404 al consultar una posición inexistente.
- Error HTTP 500 o fallo de red.
- Respuesta demorada para comprobar indicadores de carga.

Los datos simulados deben ser ficticios y no contener datos personales reales. MSW solo se usaría en pruebas; no se incorporaría al runtime de producción.

## 5. Pruebas E2E con Playwright

Playwright Test 1.56.1 está incorporado como dependencia exclusiva de desarrollo. El archivo `frontend/playwright.config.ts` inicia Vite en `127.0.0.1:4173`; las pruebas interceptan `/api/**` y usan datos ficticios, por lo que no arrancan FastAPI ni acceden a la base de datos local.

Recorridos automatizados actualmente:

1. Completar el primer acceso y crear la cuenta administradora, incluida la confirmación de resguardo del código de recuperación.
2. Iniciar sesión con la cuenta de prueba.
3. Abrir Registro físico y comprobar la visualización de folio y sus 25 posiciones.
4. Consultar una posición ocupada, verificar los datos permitidos y comprobar que no se muestra el carné de identidad.
5. Consultar una posición libre y verificar que no aparecen datos de persona o informe ni acciones de modificación.
6. Cambiar la contraseña desde Configuración.
7. Importar un CR-03, revisar y corregir los campos, guardar un borrador, recuperarlo y actualizarlo.
8. Abrir Registro físico desde el acceso directo de Inicio y comprobar el estado activo de navegación y la clase de entrada animada de la pantalla.
9. En viewport móvil de 360 px, comprobar que no existe desbordamiento horizontal de la página y que el enlace de salto al contenido funciona.

Validación CI INF-01: ejecución [47892584396](https://github.com/JoseVMacR4/Gestor-de-Cursos-de-Posgrado/actions/runs/47892584396) — SUCCESS. Se aprobaron 4 recorridos E2E, 24 pruebas Vitest, instalación reproducible y compilación TypeScript/Vite. En la rama visual, la ejecución [48610868957](https://github.com/JoseVMacR4/Gestor-de-Cursos-de-Posgrado/actions/runs/48610868957) — SUCCESS validó 25 casos Vitest, 4 recorridos E2E y compilación. La ejecución [48613077094](https://github.com/JoseVMacR4/Gestor-de-Cursos-de-Posgrado/actions/runs/48613077094) — SUCCESS validó 27 casos Vitest, los 4 E2E y la compilación, incluyendo métricas del registro y estados de carga de borradores. Después de ese run se añadieron pruebas para el texto actualizado de Inicio y el enlace de salto al contenido principal, además de un recorrido E2E responsive. La ejecución [48617356182](https://github.com/JoseVMacR4/Gestor-de-Cursos-de-Posgrado/actions/runs/48617356182) — SUCCESS validó 29 pruebas Vitest, 5 recorridos E2E y compilación, incluyendo la fecha de creación de borradores y la barra de ocupación por folio. La ejecución más reciente [48619842016](https://github.com/JoseVMacR4/Gestor-de-Cursos-de-Posgrado/actions/runs/48619842016) — SUCCESS volvió a validar los 29 casos Vitest, los 5 recorridos E2E y la compilación TypeScript/Vite; también completó correctamente la instalación de Chromium y la publicación del informe E2E. Con esta ejecución quedan validados los refinamientos de accesibilidad y los ajustes de selectores E2E. El informe Playwright se conserva como artefacto de GitHub Actions.

Quedan como ampliaciones futuras del conjunto E2E: cierre de sesión, expiración de sesión y recarga/navegación directa de rutas.

La suite E2E actual incluye 5 recorridos; los 5 quedaron aprobados en la ejecución CI indicada.

Los E2E actuales no utilizan base de datos: simulan la API en el navegador con `page.route`. No operan sobre la base de datos personal/local del usuario ni dependen de servicios externos.

## 6. Integración con GitHub Actions

El workflow frontend ejecuta actualmente en las ramas `feature/frontend-*`, `feature/inf-01-cr03-docx-import` y `feature/ui-*`, además de los PR hacia `main`:

1. Instalación reproducible desde package-lock.json.
2. Pruebas unitarias y de componentes.
3. Pruebas de integración con MSW.
4. Build TypeScript/Vite.
5. Instalación de Chromium y ejecución E2E con Playwright sobre Vite local y API simulada.

La instalación de navegadores para CI no debe convertirse en una dependencia de Internet del producto distribuido. La aplicación de producción seguirá incluyendo recursos locales y no utilizará Playwright ni MSW durante su ejecución.

## 7. Criterios para considerar cubierto el frontend

- Cada flujo crítico implementado tiene pruebas automatizadas para sus estados principales.
- Las pruebas contemplan éxito, vacío, carga y error.
- Los tests no requieren servicios externos ni datos reales.
- Los tests se ejecutan de forma repetible en CI.
- El build sigue pasando.
- Los recorridos E2E críticos pueden repetirse sobre datos temporales.
- Los fallos de pruebas impiden considerar verde la validación del cambio.

No se fija un porcentaje global de cobertura como criterio inicial: primero se prioriza cubrir los flujos de negocio y seguridad críticos. Un umbral de cobertura podrá proponerse después de observar la estructura real de componentes.

## 8. Dependencias y alcance de las siguientes fases

Herramientas incorporadas: Vitest, React Testing Library, user-event, jsdom, MSW 2.15.0 y Playwright Test 1.56.1. Todas se mantienen como dependencias exclusivas de desarrollo.

MSW y Playwright se ejecutan únicamente en CI/desarrollo. Sus dependencias y navegadores no forman parte del runtime ni del paquete distribuido. La aplicación distribuida seguirá funcionando 100 % offline.
