# Matriz de trazabilidad del proyecto

**Fecha de revisión:** 7 de diciembre de 2026  
**Base revisada:** `main` en `3d9cf88df6a8067b477becb943e1b4fd4870108d`, más `feature/inf-01-cr03-docx-import` en `e78b268b3eefce5c704525f0a388dcee7915fb4b` (validación CI satisfactoria).
**Propósito:** relacionar las partidas del presupuesto con requisitos, implementación, pruebas y documentación. Esta matriz refleja evidencias localizadas en el repositorio; no sustituye una prueba funcional de aceptación.

## Estados utilizados

- **Implementado e integrado:** existe código funcional en main y hay evidencia de validación para el alcance descrito.
- **Parcial:** existe infraestructura o lógica de dominio, pero falta integración o completar el flujo.
- **Pendiente:** no se encontró implementación funcional completa.
- **Por verificar:** existe implementación, pero faltan pruebas específicas de aceptación o evidencia del entorno final.

## Requerimientos del presupuesto

| Código | Requerimiento | Estado | Implementación localizada | Pruebas/evidencia | Documentación |
|---|---|---|---|---|---|
| SYS-01 | Modelado de base de datos | Implementado e integrado | Modelos SQLAlchemy, SQLite, migraciones y servicios de registro físico | CI SYS-01: ejecución 46488609620; 43 pruebas aprobadas | docs/SYS-01-MODELO-DATOS.md |
| SYS-02 | Arquitectura del proyecto | Parcial / aceptación pendiente | FastAPI, ciclo de vida, SQLite, servidor local, frontend React/Vite e infraestructura de escritorio | CI de backend/frontend y builds; falta prueba integral de producción/escritorio/paquete offline | docs/SYS-02-ARQUITECTURA.md |
| SYS-03 | Seguridad y login local | Implementado e integrado | Cuenta local única, Argon2id, recuperación, cambio de contraseña, sesiones y protección loopback | CI 47416474742: 104 pruebas backend y build frontend; no cubre interacción frontend | docs/SYS-03-SEGURIDAD.md |
| MAE-01 | Libros de registro | Implementado e integrado en el alcance automático | Inicialización idempotente del libro del año y primer tomo; creación física automática | CI 47847139149: 3 pruebas específicas y 107 backend aprobadas | docs/MAE-01-REGISTRO-FISICO.md |
| MAE-02 | Folios operativos | Implementado e integrado como consulta, no CRUD | Consulta Libro → Tomo → Folio → Posición y detalle autenticado | CI MAE-02 reportada satisfactoria; suite backend y build frontend; revisión local del usuario. Pruebas automatizadas de interacción frontend pendientes | docs/MAE-02-CONSULTA-FOLIOS-POSICIONES.md |
| INF-01 | Importar Informe Final | Implementado y validado en rama; pendiente de integración | Analizador local DOCX CR-03, vista previa editable, creación/listado/recuperación/actualización de borradores; sin asignación física | Backend: 125 pruebas aprobadas en CI [47892584440](https://github.com/JoseVMacR4/Gestor-de-Cursos-de-Posgrado/actions/runs/47892584440); frontend: 24 Vitest, 4 E2E y build aprobados en CI [47892584396](https://github.com/JoseVMacR4/Gestor-de-Cursos-de-Posgrado/actions/runs/47892584396) | docs/INF-01-IMPORTACION-CR03.md; docs/api.md; MANUAL_USUARIO.md |
| INF-02 | Registrar Informe Final | Parcial | Existen modelos de informes/personas y backend de dominio en report_service.py; la API actual no incluye rutas de informes ni flujo frontend | No se encontró validación end-to-end de registro desde la interfaz | docs/SYS-01-MODELO-DATOS.md; completar especificación INF |
| INF-03 | Mostrar/consultar Informe Final | Pendiente | No se encontró ruta API ni pantalla de consulta de informes | Sin pruebas funcionales del requisito | Pendiente |
| INF-04 | Editar Informe Final | Pendiente | Las reglas de protección de datos registrados existen en la capa de persistencia; no se encontró flujo de edición de informes integrado | Sin pruebas del flujo de edición desde la interfaz | docs/SYS-01-MODELO-DATOS.md; pendiente |
| SYS-04 | Motor de respaldo local ZIP | Pendiente | No se encontró servicio/flujo de respaldo implementado | Sin pruebas de creación, integridad y restauración | Pendiente |
| CER-01 | Motor de generación de certificados PDF | Pendiente | No se encontró motor funcional de certificados | Sin pruebas PDF | Pendiente |
| CER-02 | Gestión de datos y firmas de certificados | Pendiente | No se encontró interfaz/servicio funcional de gestión de datos y firmas de certificados | Sin pruebas | Pendiente |
| CER-03 | Exportación masiva de certificados | Pendiente | No se encontró flujo de exportación masiva | Sin pruebas | Pendiente |
| SYS-05 | Empaquetado y distribución ejecutable/portable | Pendiente / por verificar | Hay infraestructura de escritorio, pero no se verificó paquete final PyInstaller listo para distribución | Falta prueba en Windows limpio, WebView2, rutas persistentes y ejecución sin Internet | docs/SYS-02-ARQUITECTURA.md; pendiente |

## Partidas adicionales del presupuesto

| Código | Partida | Tratamiento documental |
|---|---|---|
| GES-01 | Reuniones y comunicación | Gestión del proyecto; no es una función de software. Registrar acuerdos y seguimiento fuera de la matriz de aceptación funcional. |
| GES-02 | Manuales y capacitación | El manual de usuario existe para autenticación y MAE-02; ampliar al completar cada módulo. |
| GES-03 | Estabilización y puesta en marcha | Pendiente de ejecución final, pruebas de aceptación y soporte de despliegue. |
| REC-01 | Depreciación de hardware | Partida de recursos/costos; no genera funcionalidad del producto. |
| REC-02 | Consumo eléctrico y conectividad | Partida de recursos/costos; no genera funcionalidad del producto. |
| REC-03 | Licencias de librerías y recursos digitales | Revisar licencias de dependencias y recursos antes de distribuir; no implica que exista una licencia comercial pendiente ya identificada. |

## Alcance y discrepancias que deben preservarse

1. El presupuesto denomina MAE-01/MAE-02 como CRUD, pero las decisiones funcionales aprobadas limitan MAE-01 a inicialización automática y MAE-02 a consulta de solo lectura. No implementar CRUD sin una nueva aprobación expresa.
2. El módulo independiente de Cursos no forma parte de la entrega actual.
3. Profesores y cursistas son datos vinculados a los informes; no constituyen áreas independientes de la interfaz en el alcance actual.
4. El número de participantes de un informe representa el número de cursistas.
5. Las reglas de asignación física y protección de informes registradas en SYS-01 no deben alterarse.
6. El requisito offline aplica al funcionamiento de la aplicación distribuida: recursos frontend locales, sin CDN ni servicios externos.
7. Un build correcto no demuestra que la interfaz funcione correctamente en todos sus recorridos. Registrar por separado pruebas de compilación, unitarias, componentes, integración y E2E.

## Próxima secuencia funcional recomendada

La siguiente partida funcional pendiente es INF-02 — Registrar Informe Final. INF-01 se implementó y validó en una rama independiente; falta revisión del usuario y aprobación para crear PR e integrar. INF-02 deberá reutilizar el servicio transaccional de registro y las reglas de asignación física existentes.

## Evidencia y mantenimiento

Actualizar esta matriz cada vez que un requisito se implemente, se valide o cambie de estado. Incluir número de PR, commit de integración, ejecución CI, pruebas manuales relevantes y limitaciones pendientes. No marcar un criterio como validado sin evidencia identificable.
