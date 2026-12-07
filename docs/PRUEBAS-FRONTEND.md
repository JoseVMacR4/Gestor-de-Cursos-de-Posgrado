# Estrategia de pruebas frontend

**Estado:** propuesta técnica documentada; herramientas de pruebas frontend aún no instaladas.  
**Fecha:** 7 de diciembre de 2026.  
**Ámbito:** frontend React + TypeScript + Vite del Gestor de Cursos de Posgrado.

## 1. Situación actual verificada

El archivo frontend/package.json contiene actualmente los scripts dev, build y preview. El script build ejecuta TypeScript y Vite. Las dependencias declaradas incluyen React, React DOM, TypeScript, Vite y el plugin de React.

No aparecen configurados Vitest, React Testing Library, user-event, MSW ni Playwright. Tampoco existe una suite automatizada de pruebas frontend en el árbol revisado.

Por tanto:

- npm run build comprueba compilación y tipado TypeScript; no prueba interacciones de usuario.
- Las pruebas backend no prueban la presentación ni los estados de React.
- La revisión manual local aporta evidencia de uso, pero no reemplaza pruebas repetibles automatizadas.
- No se deben anunciar comandos npm test hasta que se incorporen y configuren.

## 2. Niveles de prueba propuestos

| Nivel | Herramienta propuesta | Objetivo |
|---|---|---|
| Unitarias | Vitest | Funciones de formato, normalización, validación y utilidades sin renderizar componentes. |
| Componentes | Vitest + React Testing Library | Renderizar componentes y verificar lo que ve y hace el usuario. |
| Interacción | React Testing Library + user-event | Simular clics, escritura, selección, teclado y confirmaciones. |
| Integración frontend/API | Vitest + MSW | Simular respuestas HTTP, errores, latencia, sesión no válida y datos vacíos sin depender de un backend compartido. |
| Extremo a extremo (E2E) | Playwright | Ejecutar los recorridos principales en un navegador real contra la aplicación local. |

## 3. Cobertura funcional inicial

### 3.1 Acceso y sesión (SYS-03)

- Mostrar la configuración inicial cuando no existe una cuenta.
- Validar campos obligatorios y contraseña mínima de 8 caracteres.
- Mostrar el código de recuperación en el flujo inicial y exigir confirmación de guardado.
- Permitir inicio y cierre de sesión.
- Mostrar errores de credenciales, bloqueo temporal y sesión no válida sin exponer información sensible.
- Verificar que el frontend no persiste contraseñas ni tokens en localStorage o sessionStorage.

### 3.2 Consulta del registro físico (MAE-02)

- Cargar libros y mostrar estados de carga, vacío y error.
- Seleccionar libro y mostrar sus tomos.
- Seleccionar tomo y mostrar folios.
- Seleccionar folio y representar 25 posiciones.
- Diferenciar visualmente posiciones ocupadas y libres sin depender exclusivamente del color.
- Abrir detalle de posición ocupada y presentar los campos permitidos.
- Mostrar únicamente el estado para una posición libre.
- No presentar carné de identidad ni datos personales innecesarios.
- Mantener navegación coherente al cambiar libro, tomo, folio y selección.
- Ante HTTP 401, gestionar el estado de sesión de forma clara.
- Comprobar que la interfaz no ofrece acciones de alta, edición, eliminación o reasignación del registro físico.

### 3.3 Accesibilidad y robustez

- Controles interactivos accesibles por teclado.
- Etiquetas asociadas a campos.
- Estados de foco visibles.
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

Los primeros recorridos E2E recomendados son:

1. Abrir la aplicación local y completar el primer acceso en una base de datos de prueba.
2. Cerrar sesión e iniciar sesión con la cuenta de prueba.
3. Abrir Registro físico y recorrer Libro → Tomo → Folio.
4. Seleccionar una posición ocupada y verificar los datos visibles permitidos.
5. Seleccionar una posición libre y comprobar que no se muestran datos de persona o informe.
6. Simular sesión no válida y comprobar la respuesta de la interfaz.
7. Recargar la ruta y verificar que la navegación no queda rota.

Los E2E deben utilizar una base de datos temporal y datos sintéticos. No deben operar sobre la base de datos personal/local del usuario.

## 6. Integración con GitHub Actions

Cuando se apruebe la incorporación de herramientas y configuración, el workflow frontend deberá ejecutar:

1. Instalación reproducible desde package-lock.json.
2. Pruebas unitarias y de componentes.
3. Pruebas de integración con MSW.
4. Build TypeScript/Vite.
5. E2E en un job separado si el entorno de CI puede ejecutar los navegadores requeridos.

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

## 8. Dependencias y autorización

Las siguientes herramientas son propuestas y requieren aprobación antes de instalarlas o modificar package.json/package-lock.json:

- Vitest: runner de pruebas integrado con Vite.
- @testing-library/react: renderizado y consultas de componentes desde la perspectiva del usuario.
- @testing-library/user-event: simulación de interacciones.
- jsdom o happy-dom: entorno DOM para pruebas de componentes; elegir uno tras comprobar compatibilidad.
- MSW: simulación de la API.
- Playwright: automatización E2E en navegador.

Esta documentación no instala paquetes, no modifica workflows ni configura scripts. La implementación debe presentarse como un bloque técnico separado con dependencias, versiones compatibles, comandos, archivos y cambios de CI para aprobación expresa.
