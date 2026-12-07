# Trazabilidad entre presupuesto, implementación y pruebas

**Actualizado:** 2026-12-07
**Fuente funcional:** presupuesto Misc_For_Qwen/Presupuesto.htm y especificaciones aprobadas del proyecto.

Este documento relaciona cada partida del presupuesto con el estado comprobado en el repositorio. Los estados distinguen implementación parcial de un requisito completo. La presencia de modelos o servicios no acredita por sí sola un flujo de usuario terminado.

## Requerimientos funcionales y técnicos

| Código | Requerimiento presupuestado | Estado | Evidencia principal / pendiente |
|---|---|---|---|
| SYS-01 | Modelado de base de datos | Implementado e integrado | docs/SYS-01-MODELO-DATOS.md; modelos, migraciones y pruebas backend; CI #46488609620. |
| SYS-02 | Arquitectura del proyecto | Infraestructura implementada; aceptación integral pendiente | docs/SYS-02-ARQUITECTURA.md; FastAPI, frontend Vite/React y contenedor de escritorio. Empaquetado y distribución offline se validan en SYS-05. |
| SYS-03 | Seguridad y login local | Implementado e integrado | docs/SYS-03-SEGURIDAD.md; PR #5; 104 pruebas backend y build frontend en CI. No hay tests automatizados de interacción frontend. |
| MAE-01 | Libros/registro físico | Implementado e integrado | docs/MAE-01-REGISTRO-FISICO.md; inicialización automática idempotente y consulta autenticada; CI #47847139149. No es CRUD manual. |
| MAE-02 | Folios operativos | Implementado e integrado | docs/MAE-02-CONSULTA-FOLIOS-POSICIONES.md; consulta Libro → Tomo → Folio → Posición; PR #14; CI backend y build frontend. No es CRUD. |
| INF-01 | Importar Informe Final | Pendiente | Falta flujo de importación DOCX, análisis de plantilla CR-03, API, interfaz y pruebas. |
| INF-02 | Registrar Informe Final | Parcialmente preparado | Existen modelos/servicio de dominio; faltan integración API, interfaz y validación de extremo a extremo. No marcar como terminado. |
| INF-03 | Mostrar/consultar Informe Final | Pendiente | No existe flujo funcional completo de consulta de informes. |
| INF-04 | Editar Informe Final | Pendiente | No existe flujo de edición integrado. Debe respetar las restricciones de informes registrados. |
| SYS-04 | Motor de respaldo local ZIP | Pendiente | Falta implementación y validación de backup consistente, restauración y manejo de errores. |
| CER-01 | Motor de generación de certificados PDF | Pendiente | Falta motor y plantilla oficial aprobada. |
| CER-02 | Gestión de datos y firmas | Pendiente | Faltan interfaz/servicios de datos y firmas. |
| CER-03 | Exportación masiva de certificados | Pendiente | Falta proceso de exportación y pruebas de volumen/errores. |
| SYS-05 | Empaquetado y distribución ejecutable/portable | Pendiente | Falta paquete final PyInstaller, runtime WebView2 offline, pruebas en equipo limpio y validación portable. |

## Partidas adicionales del presupuesto

| Código | Partida | Estado documental |
|---|---|---|
| GES-01 | Reuniones y comunicación | Gestión del proyecto; no es funcionalidad de software. |
| GES-02 | Manuales y capacitación | Manual de usuario en evolución; capacitación final pendiente de la entrega. |
| GES-03 | Estabilización y puesta en marcha | Pendiente de fase de estabilización y aceptación final. |
| REC-01 | Depreciación de hardware | Partida de costo; no requiere módulo funcional en la aplicación. |
| REC-02 | Consumo eléctrico y conectividad | Partida de costo; no requiere módulo funcional en la aplicación. |
| REC-03 | Licencias de librerías y recursos digitales | Revisar licencias de dependencias/recursos al preparar distribución; no implica licencia comercial adicional asumida. |

## Pruebas y evidencias

- SYS-01: CI #46488609620, 43 pruebas aprobadas, 0 fallidas.
- SYS-03: CI #47416474742, 104 pruebas backend aprobadas; build frontend correcto.
- MAE-01: CI #47847139149, 3 pruebas específicas y 107 pruebas backend aprobadas; 3 warnings, 0 fallos.
- MAE-02: PR #14 y sus workflows de validación; suite backend y build frontend correctos. El usuario confirmó revisión local de la interfaz.
- Frontend: actualmente se verifica compilación TypeScript/Vite; no están configurados todavía Vitest, React Testing Library, MSW, Playwright ni axe-core. Ver docs/PRUEBAS-FRONTEND.md.

## Reglas para mantener la matriz

1. Cambiar el estado solo cuando exista implementación verificable y evidencia de pruebas.
2. Separar pruebas backend, build frontend, pruebas de interacción y validación manual.
3. No convertir MAE-01/MAE-02 en CRUD sin aprobación.
4. No declarar SYS-05 terminado hasta probar ejecución sin Internet en un equipo limpio.
5. Registrar enlaces de PR/CI y actualizar README, PROJECT_CONTEXT y CHANGELOG cuando corresponda.
