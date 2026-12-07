# Estrategia de pruebas del frontend

**Estado:** estrategia documentada; herramientas de prueba de interacción todavía no instaladas ni configuradas.
**Actualizado:** 2026-12-07

## 1. Objetivo

Establecer una estrategia progresiva para comprobar la interfaz React/TypeScript, su comunicación con la API local y los recorridos de usuario sin depender de servicios externos. La estrategia no cambia reglas de negocio ni amplía el alcance funcional.

## 2. Estado actual comprobado

El archivo frontend/package.json contiene React y React DOM como dependencias y TypeScript/Vite como herramientas de desarrollo. Los scripts disponibles son dev, build y preview. El script build ejecuta TypeScript en modo proyecto y después Vite.

En los workflows de CI revisados, el job frontend instala dependencias y ejecuta npm run build. Esto comprueba tipado y compilación, pero no ejecuta pruebas de componentes, interacciones, accesibilidad ni recorridos E2E.

No se encontraron configurados Vitest, React Testing Library, MSW, Playwright ni axe-core. Esta documentación no afirma que estén instalados.

## 3. Niveles de prueba recomendados

### 3.1 Pruebas unitarias y de componentes — Vitest + React Testing Library

Comprobar componentes aislados, renderizado, eventos y estados visibles. Casos iniciales:
- La vista de libros representa correctamente una lista con datos, una lista vacía y un error.
- La navegación habilita el nivel siguiente solo cuando existe selección válida.
- El folio muestra 25 posiciones numeradas.
- Las posiciones ocupadas y libres se distinguen por texto/semántica además de color.
- El detalle de una posición ocupada muestra solo los campos permitidos.
- Una posición libre no muestra datos de persona ni informe.
- Los formularios de autenticación presentan validaciones y mensajes de error sin exponer credenciales.

### 3.2 Pruebas de integración de frontend — Vitest + React Testing Library + MSW

Interceptar solicitudes HTTP dentro del entorno de pruebas y devolver respuestas controladas. MSW no debe llamar a Internet ni requerir un servidor remoto.
- GET de libros devuelve jerarquía de libros, tomos, folios y posiciones.
- Error 401 provoca el tratamiento de sesión no autenticada.
- Error 404 al consultar una posición muestra un mensaje comprensible.
- Error 5xx o fallo de red muestra error recuperable y no datos falsos.
- Cambiar Libro/Tomo/Folio actualiza el contenido y limpia selecciones descendientes inválidas.
- El frontend no envía operaciones de escritura para MAE-02.

### 3.3 Pruebas E2E — Playwright

Ejecutar recorridos completos contra la aplicación local iniciada para la prueba. Playwright puede ejecutar el navegador instalado por el runner; en CI se debe preparar el navegador de forma reproducible. Los tests no deben acceder a Internet ni a datos personales reales.
- Primer inicio y configuración de cuenta de prueba, login y logout.
- Navegar Libro → Tomo → Folio → Posición.
- Consultar una posición ocupada y otra libre.
- Verificar que una sesión no autenticada no puede acceder a la consulta protegida.
- Simular API no disponible y comprobar el estado de error.
- Recargar una ruta y comprobar que la aplicación recupera la vista correctamente, cuando aplique.

### 3.4 Accesibilidad — axe-core

Comprobar etiquetas accesibles, nombres de controles, contraste, foco visible, orden de tabulación y navegación por teclado. La comprobación automatizada no sustituye una revisión manual.

## 4. Matriz inicial de pruebas de MAE-02

| ID | Caso | Resultado esperado | Nivel recomendado |
|---|---|---|---|
| FE-MAE02-01 | Cargar libros | Se presentan los libros recibidos o el estado vacío. | Integración |
| FE-MAE02-02 | Seleccionar Libro | Se muestran únicamente sus tomos. | Componente/integración |
| FE-MAE02-03 | Seleccionar Tomo | Se muestran 200 folios. | Integración |
| FE-MAE02-04 | Seleccionar Folio | Se muestran 25 posiciones numeradas. | Componente |
| FE-MAE02-05 | Posición ocupada | Se distingue como ocupada y se puede consultar el detalle autorizado. | Componente/E2E |
| FE-MAE02-06 | Posición libre | Solo se informa que está libre; no se muestran datos asociados. | Componente/E2E |
| FE-MAE02-07 | API responde 401 | Se gestiona la sesión no autenticada. | Integración/E2E |
| FE-MAE02-08 | API responde 404/5xx o falla red | Se muestra error claro y la interfaz no inventa datos. | Integración |
| FE-MAE02-09 | Cambiar selección superior | Se limpian selecciones inferiores que ya no son válidas. | Componente |
| FE-MAE02-10 | Intento de modificación | MAE-02 no ofrece acciones de escritura. | E2E/revisión |

## 5. Integración continua

La secuencia objetivo del job frontend será:
1. Configurar Node.js 22.
2. Instalar exactamente las dependencias fijadas en package-lock.json mediante npm ci.
3. Ejecutar comprobación TypeScript y build de producción.
4. Ejecutar Vitest en modo CI.
5. En un job E2E separado, iniciar backend y frontend locales y ejecutar Playwright.
6. Publicar resultados y artefactos de diagnóstico sin incluir bases de datos reales, credenciales ni información personal.

Los cambios de dependencias, scripts y workflows requieren aprobación específica conforme a MODEL_ROL.md. Este documento por sí solo no autoriza instalar paquetes ni modificar CI.

## 6. Orden de adopción recomendado

1. Añadir Vitest y React Testing Library; crear configuración y primera prueba del renderizado principal.
2. Cubrir navegación y estados MAE-02 con MSW o mocks locales.
3. Integrar Vitest en el workflow de frontend.
4. Añadir Playwright para recorridos de login y consulta física.
5. Añadir axe-core para comprobaciones automatizadas de accesibilidad.

Antes de instalar cada grupo de dependencias, presentar versiones concretas, motivo, alternativa nativa y efecto sobre el lockfile. Mantener la ejecución de pruebas offline siempre que sea posible; la descarga inicial de paquetes pertenece al entorno de desarrollo/CI, nunca al runtime de la aplicación.
