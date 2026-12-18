### [2026-12-18] Registro físico oficial: folio, vuelta y cierre de remanentes

- **Contexto:** las orientaciones oficiales de la institución establecen que los 200 lados físicos de cada tomo se identifican como 100 folios numerados, cada uno con anverso y vuelta. La vuelta continúa la numeración desde 26 hasta 50. Además, los espacios no utilizados al terminar un informe no deben quedar disponibles para el siguiente.
- **Decisiones aprobadas:** cada tomo conserva 200 lados físicos en su secuencia interna. Los lados impares representan el anverso (Folio 1, Folio 2, ... Folio 100) y los pares representan sus vueltas (Folio 1 vuelta, Folio 2 vuelta, ... Folio 100 vuelta). Cada lado contiene 25 espacios: el anverso muestra 1–25 y la vuelta 26–50.
- **Asignación:** las personas de un informe continúan en secuencia correlativa al pasar del anverso a la vuelta y a los folios siguientes. El siguiente informe comienza en el lado físico posterior al último utilizado por el informe anterior.
- **Cierre:** si el informe termina antes de completar su último lado, los espacios restantes quedan cerrados/no disponibles. No se asignan, no se reutilizan y no deben presentarse como libres. Un lado totalmente ocupado no necesita cierre adicional.
- **Persistencia y compatibilidad:** se mantiene la secuencia interna existente de los 200 lados y los identificadores de folios/posiciones. La migración 0008 añade el estado persistente de cierre y reconstruye los remanentes de asignaciones anteriores, sin recrear registros ni reasignar personas.
- **Interfaz:** MAE-02 debe mostrar de forma distinta Folio N y Folio N vuelta, las posiciones visibles 1–25 / 26–50 y los tres estados ocupada, libre y no disponible. La consulta permanece de solo lectura.
- **Restricciones:** conservar las 5.000 posiciones por tomo, las 25 posiciones por lado, la asignación transaccional, la protección de informes registrados y el funcionamiento 100 % offline.
- **Estado:** APROBADO PARA IMPLEMENTACIÓN EN LA RAMA feature/mae-01-folio-vuelta-closure; pendiente de CI y PR.
- **Aprobada por:** Usuario.
- **Fecha de aprobación:** 2026-12-18.

---

### [2026-12-14] Identidad institucional, paleta cromática y numeración para impresión

- **Contexto:** antes de INF-02 se actualizan la identidad visible de la aplicación y la regla de representación de números en documentos impresos. La asignación física existente ya identifica cada posición dentro de su folio.
- **Decisiones aprobadas:** en el acceso se muestra «Facultad de Ciencias Médicas «Mariana Grajales Cuello»» y debajo «Departamento de Investigación y Posgrado». Tras autenticar, el nombre del producto es «Gestor de Actividades de Superación Profesional». La paleta institucional de interfaz utiliza azul `#0097E6` y morado `#291673`, con degradados entre ambos cuando corresponda.
- **Regla de numeración original:** anverso 1–25 y vuelta 26–50, conforme a la decisión posterior del 2026-12-18.
- **Separación de conceptos:** la secuencia interna de personas continúa dentro del informe; el número impreso se obtiene de la posición física y añade 25 en la vuelta.
- **Estado:** la parte de identidad institucional y paleta cromática continúa vigente; la regla de numeración anterior fue sustituida por la decisión del 2026-12-18.
- **Aprobada por:** Usuario.
- **Fecha de aprobación:** 2026-12-14.

---

### [2026-12-07] INF-01 — Importación del Informe Final CR-03

- **Contexto:** se revisó el modelo oficial `Modelo Informe Final CR-03 OFICIAL.docx`, de dos páginas, con una tabla de datos generales/profesores y otra de cursistas con evaluación satisfactoria. El modelo muestra 30 filas por relación.
- **Decisión aprobada:** implementar importación local DOCX con vista previa editable y guardado de borradores. Las 30 filas son únicamente una representación del formulario oficial y no constituyen un límite de profesores o cursistas. El parser debe leer todas las filas pobladas, incluidas las añadidas en páginas/filas adicionales.
- **Reglas de datos:** separar profesores y cursistas; conservar el orden; el primer profesor es el principal; el número de participantes se calcula a partir de los cursistas; Libro No. y Folio No. del documento no se importan como asignaciones físicas.
- **Visto bueno y certificación:** el Vice Director Docente y el coordinador/profesor principal son datos distintos. El coordinador se deriva del primer profesor. Las imágenes de firmas no se aceptan automáticamente como referencias de firma válidas.
- **Flujo:** analizar DOCX sin persistencia; revisar/corregir; guardar como `DRAFT`; recuperar y actualizar borradores; mantenerlos sin libro asociado ni asignaciones físicas. El registro definitivo corresponde a INF-02 y reutilizará el servicio transaccional existente.
- **Dependencias aprobadas:** `python-docx>=1.1,<2` para interpretar tablas/celdas combinadas localmente y `python-multipart>=0.0.20,<1` para recibir el DOCX mediante FastAPI. Se consideró lectura XML/ZIP manual; se eligió python-docx para evitar duplicar el análisis de estructura Word. No se utilizan servicios OCR/cloud ni servicios externos en runtime.
- **Pruebas:** backend incluye parser, validación DOCX, autenticación, vista previa sin persistencia, guardado, recuperación, actualización y protección de informes registrados. Frontend cubre importación, corrección, borradores y validaciones; Playwright recorre el flujo con API simulada.
- **Rama:** `feature/inf-01-cr03-docx-import`; no se crea PR ni se integra a `main` sin aprobación explícita.
- **Validación:** GitHub Actions backend [47892584440](https://github.com/JoseVMacR4/Gestor-de-Cursos-de-Posgrado/actions/runs/47892584440) — SUCCESS, 125 pruebas aprobadas. GitHub Actions frontend [47892584396](https://github.com/JoseVMacR4/Gestor-de-Cursos-de-Posgrado/actions/runs/47892584396) — SUCCESS, 24 pruebas Vitest, 4 recorridos E2E, instalación reproducible y build completados.
- **Estado:** IMPLEMENTADO Y VALIDADO EN RAMA; pendiente de revisión del usuario y aprobación para PR. No integrado en `main`.
- **Aprobada por:** Usuario.
- **Fecha de aprobación:** 2026-12-07.

---

### [2026-12-07] Pruebas E2E frontend con Playwright

- **Contexto:** las pruebas de componentes e integración con MSW no ejecutan la aplicación en un navegador real ni recorren el ciclo completo de interfaz.
- **Decisión aprobada:** incorporar Playwright Test 1.56.1 como dependencia exclusiva de desarrollo y ejecutar Chromium en GitHub Actions contra el servidor Vite local.
- **Cobertura:** configuración inicial de cuenta, autenticación, navegación del registro físico Libro → Tomo → Folio, detalle de posiciones ocupadas/libres y cambio de contraseña. Las respuestas de API se simulan en el navegador; no se inicia FastAPI ni se accede a bases de datos personales.
- **CI:** instalar Chromium, ejecutar `npm run test:e2e`, mantener `npm test` y `npm run build`. El lockfile se sincroniza en la rama de trabajo y se conserva mediante commit automatizado del workflow.
- **Restricciones:** no modificar código de producción, reglas de negocio ni runtime; Playwright y Chromium no se distribuyen con la aplicación. No se requieren servicios remotos para ejecutar la aplicación ni las pruebas, salvo la descarga inicial de dependencias/navegador durante CI.
- **Entorno CI:** fijado en Ubuntu 24.04 porque Playwright 1.56.1 no admite el Ubuntu 26.04 ofrecido por `ubuntu-latest` en esta fecha. El lockfile queda versionado y el workflow conserva permisos `contents: read`.
- **Validación:** GitHub Actions [47880014398](https://github.com/JoseVMacR4/Gestor-de-Cursos-de-Posgrado/actions/runs/47880014398) — SUCCESS. `npm ci`, 19 pruebas Vitest, instalación de Chromium, 3 pruebas E2E y `npm run build` completados correctamente. El informe E2E se publica como artefacto por 7 días.
- **Estado:** IMPLEMENTADO Y VALIDADO EN `feature/frontend-playwright-e2e`; pendiente de revisión del usuario y PR.
- **Aprobada por:** Usuario.
- **Fecha de aprobación:** 2026-12-07.

---

### [2026-12-07] Integración frontend/API mediante MSW

- **Contexto:** las pruebas de componentes simulaban `fetch` directamente. Se requiere interceptar las solicitudes HTTP en el límite de red para validar los estados de la interfaz sin iniciar el backend.
- **Decisión aprobada:** incorporar MSW 2.15.0 como dependencia exclusiva de desarrollo y utilizar `setupServer` con handlers HTTP en las pruebas de React.
- **Cobertura:** respuestas correctas de autenticación y consulta física, errores HTTP 401, 404 y 500, respuesta 503 con reintento, datos vacíos, error de red, respuesta demorada y rechazo de solicitudes no declaradas.
- **Restricciones:** no importar MSW desde código de producción, no modificar rutas ni reglas de negocio, no depender de backend o servicios remotos durante pruebas y conservar la ejecución 100 % offline del producto distribuido. Playwright queda fuera de este bloque.
- **Lockfile:** el workflow de GitHub Actions sincroniza el lockfile de npm en la rama de trabajo antes de ejecutar `npm ci`; el cambio se conserva como commit automatizado.
- **Validación:** GitHub Actions [47877604461](https://github.com/JoseVMacR4/Gestor-de-Cursos-de-Posgrado/actions/runs/47877604461) — SUCCESS. `npm ci`, 19 pruebas (18 de interfaz/API y 1 de humo) y `npm run build` completados correctamente.
- **Estado:** IMPLEMENTADO Y VALIDADO EN LA RAMA `feature/frontend-api-integration-tests`; pendiente de revisión y PR.
- **Aprobada por:** Usuario.
- **Fecha de aprobación:** 2026-12-07.

---

### [2026-12-07] Infraestructura inicial de pruebas frontend

- **Contexto:** el frontend React + TypeScript + Vite no disponía de un ejecutor de pruebas ni de pruebas automatizadas de componentes e interacciones.
- **Decisión aprobada:** incorporar Vitest `^3.2.4`, React Testing Library `^16.3.0`, user-event `^14.6.1` y jsdom `^26.1.0` como dependencias exclusivas de desarrollo; añadir scripts de ejecución, configuración de Vitest, una prueba de humo y un workflow dedicado de GitHub Actions.
- **Restricciones:** las herramientas no forman parte del runtime de producción ni de la distribución offline. No incorporar MSW ni Playwright en este bloque. No modificar `main` directamente.
- **Validación:** el workflow de GitHub Actions ejecutó correctamente `npm ci`, `npm test` y `npm run build` en el run `47873527669`; el trabajo finalizó con conclusión SUCCESS.
- **Archivo de bloqueo:** `frontend/package-lock.json` está incorporado a la rama y sincronizado con las dependencias declaradas en `frontend/package.json`. El workflow utiliza `npm ci` para comprobar la instalación reproducible.
- **Alcance:** esta entrega incorporó únicamente la infraestructura base y una prueba de humo de interacción. MSW, Playwright y las pruebas funcionales específicas de pantallas/API quedaron para bloques posteriores aprobados por separado.
- **Estado:** IMPLEMENTADO, VALIDADO E INTEGRADO EN `main` mediante PR #16; merge commit `073c81ea719ab4e54b853dcbbfe8f28a457bc2c4`.
- **Aprobada por:** Usuario.
- **Fecha de aprobación:** 2026-12-07.

---

### [2026-12-07] Pruebas de componentes e interacciones del frontend

- **Contexto:** tras integrar la infraestructura de Vitest y React Testing Library, se requiere automatizar los flujos de interfaz existentes para SYS-03 y MAE-02 sin depender de un backend compartido.
- **Decisión aprobada:** añadir pruebas de interacción con React Testing Library y user-event, simulando `fetch` dentro de cada caso de prueba.
- **Cobertura:** configuración inicial de cuenta, validación de confirmación, inicio de sesión, errores de autenticación, recuperación y cierre de sesión; navegación principal; estados vacío/error del registro físico; selección de libro, tomo y folio; detalle de posiciones ocupadas/libres; validación y cambio de contraseña.
- **Restricciones:** no añadir MSW ni Playwright en este bloque; no modificar las reglas de negocio ni añadir funcionalidades; conservar las dependencias de pruebas como dependencias exclusivas de desarrollo y el funcionamiento offline del producto.
- **CI:** el workflow de frontend valida instalación reproducible, pruebas y build en GitHub Actions tanto al actualizar ramas `feature/frontend-*` como al abrir PR hacia `main`.
- **Documentación:** actualizar `docs/PRUEBAS-FRONTEND.md` con el estado real y la cobertura automatizada.
- **Validación:** GitHub Actions [47875682724](https://github.com/JoseVMacR4/Gestor-de-Cursos-de-Posgrado/actions/runs/47875682724) — SUCCESS. Instalación `npm ci`, 15 pruebas de interfaz + 1 prueba de humo y `npm run build` completados correctamente.
- **Estado:** IMPLEMENTADO Y VALIDADO EN LA RAMA `feature/frontend-component-tests`; pendiente de revisión y PR.
- **Aprobada por:** Usuario.
- **Fecha de aprobación:** 2026-12-07.

---

# DECISIONS — Registro de decisiones del proyecto

### [2026-12-07] Sincronización de documentación y estrategia de pruebas frontend

- **Contexto:** la implementación de MAE-02 se integró en `main`, pero documentos principales aún describían su implementación como pendiente. La documentación también necesitaba distinguir la infraestructura de SYS-02 de su aceptación integral y reflejar con precisión las capacidades reales de pruebas frontend.
- **Decisión aprobada:** sincronizar los documentos técnicos y de usuario con el estado verificable del repositorio; añadir matriz de trazabilidad, estrategia de pruebas frontend y changelog inicial. Mantener sin cambios el código funcional, dependencias y workflows.
- **Alcance:** README, PROJECT_CONTEXT, DECISIONS, SYS-02, MAE-02, manual de usuario, API, matriz de trazabilidad, estrategia de pruebas frontend y CHANGELOG.
- **Restricciones:** no ampliar MAE-01/MAE-02 a CRUD; no instalar herramientas de pruebas ni modificar CI en esta actualización; no abrir PR ni fusionar sin aprobación posterior.
- **Estado:** DOCUMENTACIÓN ACTUALIZADA EN LA RAMA `docs/synchronize-project-documentation`; pendiente de revisión del usuario. No se ha abierto PR ni realizado merge.
- **Aprobada por:** Usuario.
- **Fecha de aprobación:** 2026-12-07.

---


> Registro histórico de las decisiones aprobadas para el proyecto
> Gestor-de-Cursos-de-Posgrado.
>
> Cada entrada documenta el contexto, las opciones consideradas,
> la decisión elegida, sus motivos y su estado actual.
>
> Las decisiones sustituidas se conservan para mantener la trazabilidad.
> Una decisión no autoriza por sí misma su implementación.

---

### [2026-12-07] Especificación funcional de MAE-02 — Consulta de folios y posiciones

- **Contexto:** MAE-01 inicializa y expone la estructura física anual para consulta. Se requiere concretar la navegación operativa de libros, tomos, folios y posiciones, incluyendo la identificación de la persona y el informe asociados a una posición ocupada.
- **Decisión aprobada:** implementar una consulta autenticada y exclusivamente de lectura con jerarquía Libro → Tomo → Folio → Posición.
- **Contenido de consulta original (actualizado el 2026-12-18):** libros por año; tomos por libro; 200 lados físicos por tomo que se muestran como 100 folios con anverso/vuelta; 25 posiciones por lado; estados ocupada/libre/no disponible. El detalle de una posición ocupada mostrará nombre completo, tipo de persona (profesor/cursista), correlativo dentro del informe, título de actividad/informe, curso académico y ubicación física completa.
- **Privacidad:** no mostrar carné de identidad ni datos personales que no sean necesarios. Una posición libre no tendrá detalle de persona ni informe.
- **Restricciones:** no se permiten operaciones de alta, edición, eliminación, anulación, reasignación ni reutilización de posiciones. Se conserva el funcionamiento 100 % offline y la autenticación local existente.
- **Validación prevista:** pruebas backend de estructura, ocupación, detalle, posiciones libres, autenticación y ausencia de modificaciones; pruebas frontend de navegación, estados y detalle.
- **Fuera del alcance:** CRUD del registro físico, edición/registro de informes y personas, exportación/impresión y módulos independientes de Cursos, Profesores o Cursistas.
- **Documento:** `docs/MAE-02-CONSULTA-FOLIOS-POSICIONES.md`.
- **Estado:** IMPLEMENTADO, VALIDADO E INTEGRADO EN `main` mediante PR #14; merge commit `21ff61fa0a96725774521b612e7cd77d4accd06e`. La implementación conserva el alcance de solo lectura y no incorpora CRUD.
- **Aprobada por:** Usuario.
- **Fecha de aprobación:** 2026-12-07.

---

### [2026-12-04] Implementación y validación de SYS-03 — Seguridad y Login Local

- **Contexto:** proteger el acceso a la aplicación local mediante una cuenta administradora única y sin servicios externos.
- **Decisiones implementadas:** cuenta única creada en primer inicio; contraseña mínima de 8 caracteres; Argon2id para contraseñas y códigos de recuperación; código aleatorio de 32 bytes, de un solo uso y rotado al recuperar; cinco fallos consecutivos y bloqueo temporal de 60 segundos.
- **Implementación:** endpoints de estado, setup, login, logout, recuperación y cambio de contraseña; sesiones en memoria con tokens aleatorios cuyo hash SHA-256 conserva `SessionStore`; cookie `gestor_session` HttpOnly, SameSite Strict y Path `/`; limitadores separados; auditoría; middleware de validación Host/Origin loopback; limpieza de sesiones en el cierre del lifespan FastAPI.
- **Migraciones:** versión 4 añade el hash de recuperación; versión 5 refuerza la cuenta única; versión 6 incorpora auditoría.
- **Frontend:** configuración inicial, login, visualización única y confirmación del código, recuperación con código rotado, cambio de contraseña y cierre de sesión con feedback de error.
- **Validación:** GitHub Actions `47416474742` — SUCCESS. Backend: 104 pruebas aprobadas, 3 warnings. Frontend: `npm run build` correcto. No hay pruebas automatizadas de interacción frontend.
- **Rama:** `feature/sys-03-security`. **Commit final de la rama:** `e865242353b78ad0f79ccf35945d6ea8f60f21fc`. **Merge commit:** `8cd4baa9f50a1092326a6517a47d6cddfa63d5ca`.
- **Estado:** IMPLEMENTADO, VALIDADO E INTEGRADO EN `main` mediante el PR #5.
- **Pendiente:** definir y documentar el procedimiento de mantenimiento local si se pierden contraseña y código de recuperación.

---

## [2026-11-30] Arquitectura web local empaquetada como aplicación Windows

- **Contexto:**
  Se desea disponer de una aplicación Windows con ventana propia,
  interfaz web moderna y funcionamiento completamente offline.
  La arquitectura inicial basada en PySide6 se considera sustituible
  por una solución web local empaquetada.

- **Opciones consideradas:**
  - A: Aplicación web local dentro de una ventana nativa de escritorio.
  - B: Aplicación web local abierta directamente en Chrome o Edge.
  - C: Aplicación híbrida basada en Electron.

- **Elegida y por qué:**
  Opción A: aplicación web local dentro de una ventana nativa de Windows.
  Se elige para modernizar la interfaz y facilitar su evolución,
  manteniendo Python como núcleo de negocio y SQLite como almacenamiento local.

- **Stack tecnológico aprobado:**
  - Frontend: React + TypeScript + Vite.
  - Backend: Python 3.12 + FastAPI + Uvicorn.
  - Escritorio: pywebview.
  - Base de datos: SQLite 3.
  - ORM: SQLAlchemy 2.
  - Documentos: python-docx.
  - PDF: ReportLab.
  - Contraseñas: bcrypt o argon2-cffi.
  - Configuración: python-dotenv.
  - Empaquetado: PyInstaller 6.
  - Pruebas: pytest y Vitest.
  - Calidad de código Python: Ruff.

- **Condiciones obligatorias:**
  - Mantener todas las reglas de negocio aprobadas.
  - Mantener el alcance funcional existente.
  - No añadir ni eliminar funcionalidades por esta decisión.
  - Funcionamiento 100 % offline.
  - No depender de CDN, servicios remotos ni APIs externas.
  - La API local debe escuchar exclusivamente en 127.0.0.1.
  - La aplicación debe disponer de una ventana propia de Windows.
  - La distribución debe contemplar los recursos necesarios para funcionar sin conexión.

- **Implementación:**
  La aprobación de esta arquitectura no significa que esté implementada.
  Los detalles técnicos pendientes deberán resolverse durante los requerimientos correspondientes.

- **Estado:** VIGENTE.
- **Aprobada por:** Usuario.
- **Fecha de aprobación:** 2026-11-30.
- **Commit:** `81e3c27f9344ea26687ec7330198831e8f64de70`.


## [2026-11-30] Implementación y validación de SYS-01

- **Contexto:** Se completó la implementación del modelo de datos y las reglas de asignación física aprobadas para SYS-01.

- **Implementación:**
  - Nueve modelos SQLAlchemy y sus relaciones de persistencia.
  - Migraciones incrementales SQLite hasta la versión 3.
  - Creación de tomos, folios y posiciones físicas.
  - Servicio transaccional de registro y asignación física de profesores y cursistas.
  - Protección de informes registrados mediante triggers SQLite.

- **Protecciones aplicadas:**
  - Impedir eliminar informes registrados y modificar sus datos protegidos; solo el título permanece editable.
  - Impedir altas/bajas de personas y cambios de orden, correlativo y datos académicos protegidos.
  - Permitir la edición de nombres y carnés; para cursistas, también procedencia y especialidad.
  - Impedir cambios en asignaciones físicas y proteger la estructura física que ya contiene registros.

- **Validación:**
  - Workflow: `validate-sys-01.yml`.
  - GitHub Actions: SUCCESS.
  - 43 pruebas aprobadas; 0 fallidas.
  - Instalación de dependencias y verificación de sintaxis Python: correctas.
  - Ejecución: [46488609620](https://github.com/JoseVMacR4/Gestor-de-Cursos-de-Posgrado/actions/runs/46488609620).

- **Rama:** `feature/sys-01-database-model`.
- **Commit de implementación:** `a2dcd3243873e2bdd027107e7a81466437433038`.
- **Estado:** IMPLEMENTADO Y VALIDADO EN CI. La rama no se ha fusionado con `main`.

---

## [2026-11-30] Modelo de datos SYS-01 y asignación física de informes

- **Contexto:**
  Se requiere definir la persistencia de libros, tomos, folios, posiciones,
  informes finales, profesores y cursistas, manteniendo la correspondencia
  entre el registro digital y los libros físicos.

- **Decisión aprobada:**
  Se establece un modelo relacional con las entidades `users`, `books`,
  `volumes`, `folios`, `folio_slots`, `reports`, `report_persons`,
  `folio_entries` y `report_approvals`.

- **Reglas principales:**
  - Cada libro corresponde a un año.
  - Cada tomo contiene 200 lados físicos agrupados en 100 folios con anverso y vuelta; cada lado tiene 25 posiciones físicas.
  - Cada informe comienza en la posición 1 del primer folio no utilizado.
  - Las personas se asignan consecutivamente: profesores primero y cursistas después.
  - El primer profesor es el profesor principal.
  - Regla de numeración original sustituida el 2026-12-18: la posición visible es 1..25 en el anverso y 26..50 en la vuelta.
  - La posición física vuelve a 1 al cambiar de folio.
  - Los espacios sobrantes del último folio de un informe no se reutilizan.
  - Al agotarse un tomo, la asignación continúa en el siguiente tomo del libro.
  - El número de participantes cuenta exclusivamente a los cursistas.
  - Tras el registro definitivo no se eliminan informes ni personas, no se
    modifica la asignación física y solo se permiten las ediciones personales
    y del título expresamente definidas.

- **Integridad:**
  Se establecen restricciones de unicidad, claves foráneas y rangos, junto con
  validaciones transaccionales para la creación de tomos/folios/posiciones,
  asignación de personas, consistencia entre informe y ubicación y protección
  de informes registrados.

- **Documento técnico:** `docs/SYS-01-MODELO-DATOS.md`.
- **Estado del diseño:** APROBADO.
- **Estado de implementación:** IMPLEMENTADO Y VALIDADO; detalle y evidencia registrados en la entrada de finalización SYS-01 del 2026-11-30.
- **Aprobada por:** Usuario.
- **Fecha de aprobación:** 2026-11-30.

---

## [2026-11-24] Reglas de jerarquía y numeración de registros

- **Contexto:**
  Cada libro corresponde a un año, se divide en tomos (200 lados físicos, agrupados
  como 100 folios con anverso y vuelta; cada lado contiene 25 espacios, equivalente
  a 5.000 espacios por tomo). Cada informe inicia en el siguiente lado físico vacío.
  Los remanentes del último lado de cada informe no se reutilizan.

- **Opciones consideradas:**
  Numeración global continua sin reinicio vs. numeración correlativa (`1..N`)
  reiniciada por informe con conteo de posiciones/huecos no reutilizables en los folios.

- **Elegida y por qué:**
  La asignación física de personas mantiene su orden interno; el número visible es 1..25 en el anverso y continúa 26..50 en la vuelta del mismo folio. Los espacios sobrantes del último folio ocupado quedan vacíos/no ocupables para otros informes.

- **Estado:** VIGENTE; la definición física se precisó el 2026-12-18 mediante la decisión superior de folio/vuelta y cierre de remanentes.
- **Aprobada por:** Usuario.
- **Fecha de aprobación:** 2026-11-24.
- **Commit:** No consta en el registro disponible.

---

## [2026-11-24] Selección tecnológica inicial con PySide6

- **Contexto:**
  Se requiere una aplicación de escritorio local con login y respaldos locales
  (SYS-03, SYS-04), importación de informes `.docx` (INF-01), emisión masiva de
  certificados PDF (CER-01, CER-03), empaquetado ejecutable/portable (SYS-05),
  aislamiento total de dependencias y jerarquía de registro Libro → Tomo → Folio → Número.

- **Opciones consideradas:**
  Se consideró PySide6 frente a CustomTkinter. El contexto original también
  registra que la opción web local había sido descartada en esa etapa.

- **Elegida y por qué:**
  Se seleccionó inicialmente PySide6 para la interfaz de escritorio.
  También se aprobaron los siguientes criterios técnicos iniciales:
  - Python 3.12 y entorno virtual `.venv` obligatorio.
  - `.env` para configuración local, sin incluir secretos en el repositorio.
  - Rutas junto al ejecutable para facilitar la portabilidad y los respaldos.
  - SQLite 3 y SQLAlchemy 2.
  - `PRAGMA user_version` para el control de versión del esquema, evitando
    inicialmente la complejidad de Alembic en un empaquetado monousuario local.
  - `sqlite3.Connection.backup()` dentro de `.zip` para respaldos consistentes
    en caliente.
  - `audit_log` ligero para registrar operaciones clave.
  - PyInstaller 6 para el empaquetado portable.

- **Estado:** PARCIALMENTE SUSTITUIDA.
  La elección de PySide6 como interfaz gráfica queda sustituida por la decisión
  del 2026-11-30.

  Los criterios de SQLite, SQLAlchemy, `.venv`, `.env`, rutas portables,
  respaldos, auditoría y empaquetado permanecen como antecedentes del diseño
  inicial. Su compatibilidad y detalle de implementación deberán contrastarse
  con la arquitectura vigente antes de implementarlos.

- **Aprobada por:** Usuario.
- **Fecha de aprobación:** 2026-11-24.
- **Commit:** No consta en el registro disponible.
