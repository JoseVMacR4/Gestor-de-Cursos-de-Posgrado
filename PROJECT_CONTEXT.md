# PROJECT_CONTEXT — Estado y cronología del desarrollo

> Documento vivo. Se actualiza tras cada decisión aprobada o cambio de estado confirmado.
>
> Propósito: permitir que cualquier modelo o desarrollador retome el proyecto conociendo qué se decidió, qué se implementó, qué está pendiente y cuáles son las reglas que no deben alterarse.
>
> **Nota sobre el estado (2026-12-18):** Los PR #27 y #28 de INF-01 están fusionados en main. El main actual parte del commit a66ec44c02855c580dd8d1800808d340c931fef3. Antes de continuar el resto de INF-01 se abrió la rama feature/mae-01-folio-vuelta-closure para adecuar el registro físico a las orientaciones oficiales: 100 folios numerados, cada uno con anverso y vuelta, 25 posiciones por lado (1–25 y 26–50), y cierre persistente de los espacios sobrantes del lado donde termina cada informe. La rama incluye la migración 0008 y actualizaciones de backend, interfaz, pruebas y documentación. Pendiente la validación de GitHub Actions y PR; todavía no está integrada en main.

**Nota histórica (2026-12-10):** SYS-01, SYS-03, MAE-01 y MAE-02 están implementados, validados e integrados en `main`. INF-01 fue integrado mediante el PR #20 (commit `317ec59fb6fc2cb149151995fb7e7d240975ebee`): importación local CR-03, vista previa editable y gestión de borradores. La rama activa de mejoras visuales es `feature/ui-modern-fluid`, creada desde el `main` posterior a INF-01. La iteración incluye transiciones, microinteracciones, accesibilidad con movimiento reducido, resumen de ocupación del registro físico, carga DOCX por arrastre y mejoras de estados de espera al consultar/abrir borradores. La ejecución CI `48615821792` terminó SUCCESS: 29 pruebas Vitest, 5 recorridos E2E y compilación TypeScript/Vite. Incluye mejoras responsive/accesibles, enlace de salto al contenido y recorrido móvil a 360 px. La iteración más reciente añade fecha de creación visible en borradores, resumen de ocupación por folio y nombres accesibles que identifican las acciones de apertura. CI `48617356182` confirmó 29 pruebas Vitest, 5 E2E y compilación; la mejora posterior de accesibilidad está pendiente de nueva validación. No se ha creado PR ni se ha integrado esta rama. INF-02, INF-03, INF-04, respaldos, certificados y distribución final siguen pendientes o parciales según la matriz.

---

## 1. Resumen del proyecto

- **Nombre:** Sistema de Gestión de Cursos de Posgrado (`Gestor-de-Cursos-de-Posgrado`).
- **Objetivo:** Aplicación de escritorio local, construida con tecnologías web, para centralizar el registro de libros, tomos, folios y números operativos de cursos de posgrado; importar y gestionar informes finales `.doc` y `.docx`; y automatizar la generación y exportación masiva de certificados PDF.
- **Modalidad de uso:** Aplicación web local dentro de una ventana nativa de Windows, distribuida como ejecutable/carpeta portable.
- **Requisito de conectividad:** 100 % offline durante la ejecución. No debe depender de servicios remotos, cuentas externas, CDN, fuentes remotas ni APIs de Internet.
- **Entorno objetivo:** Windows 10 de 64 bits / Windows 11, sujeto a validación de compatibilidad del runtime WebView2 y del empaquetado final.

### 1.1 Stack tecnológico aprobado

La siguiente arquitectura fue aprobada por el usuario el **2026-11-30**. Las versiones concretas de las dependencias nuevas deberán fijarse en los archivos de dependencias cuando corresponda; no se deben inventar números de versión no acordados.

| Área | Tecnología aprobada | Responsabilidad |
|---|---|---|
| Lenguaje backend | Python 3.12 | Lógica de aplicación y servicios del sistema |
| Entorno Python | `.venv` obligatorio | Aislamiento de dependencias para desarrollo, pruebas y empaquetado |
| Interfaz | React + TypeScript | Interfaz web y componentes visuales |
| Herramienta frontend | Vite | Desarrollo y compilación de los recursos frontend |
| Estilos | CSS | Presentación visual de la aplicación |
| Backend/API | FastAPI | API local, validaciones y coordinación de servicios |
| Servidor ASGI | Uvicorn | Ejecución local del backend |
| Contenedor de escritorio | pywebview | Ventana nativa de Windows para mostrar la interfaz web local |
| Base de datos | SQLite 3 | Persistencia local |
| ORM | SQLAlchemy 2.0+ | Modelado y acceso a datos |
| Procesamiento Word | python-docx 1.1+ y LibreOffice Writer local | Lectura DOCX y conversión local de DOC heredado para `INF-01` |
| Generación PDF | ReportLab 4.2+ | Certificados, maquetación de impresión y exportación masiva |
| Hash de contraseñas | Argon2id (`argon2-cffi`) | Hash de contraseñas y códigos de recuperación locales, sin almacenar valores en texto plano |
| Configuración | python-dotenv | Carga de configuración local durante desarrollo; no almacenar secretos reales en el repositorio |
| Empaquetado | PyInstaller 6.x | Distribución del backend, el contenedor de escritorio y recursos requeridos |
| Pruebas backend | pytest | Pruebas unitarias y de integración de Python |
| Pruebas frontend | Vitest | Pruebas de componentes y lógica frontend |
| Calidad Python | Ruff | Linting y formateo de Python |

**Importante sobre frontend y runtime:** React, TypeScript, Vite y sus dependencias se utilizan para desarrollar y compilar la interfaz. La aplicación distribuida debe incluir los recursos frontend ya compilados; el usuario final no debe necesitar Node.js, npm ni conexión a Internet para ejecutar el programa.

### 1.2 Componentes conservados y sustituidos

- **Se sustituye:** PySide6 como tecnología de interfaz gráfica.
- **Se incorpora:** React, TypeScript, Vite, FastAPI, Uvicorn y pywebview.
- **Se conserva:** Python 3.12, SQLite 3, SQLAlchemy 2.0+, python-docx, ReportLab, `argon2-cffi` con Argon2id, python-dotenv y PyInstaller 6.x.
- **Se amplía el conjunto de pruebas:** pytest se mantiene y se incorpora Vitest para frontend.
- **Se conserva la obligación:** desarrollo, pruebas y empaquetado Python se ejecutan dentro de `.venv`; nunca usar el intérprete global.

### 1.3 Arquitectura lógica aprobada

1. **Frontend:** React + TypeScript presenta las páginas, tablas, formularios, navegación y validaciones de interfaz.
2. **Backend:** FastAPI expone una API local y coordina autenticación, validaciones, reglas de negocio y servicios.
3. **Servidor local:** Uvicorn ejecuta FastAPI en el propio equipo.
4. **Persistencia:** SQLAlchemy accede a SQLite local.
5. **Servicios documentales:** python-docx procesa los informes `.docx`; ReportLab genera certificados y documentos PDF.
6. **Ventana de escritorio:** pywebview abre la interfaz web local en una ventana de Windows.
7. **Distribución:** PyInstaller empaqueta los componentes Python y los recursos necesarios para la ejecución offline.

El servidor Uvicorn se ejecuta en loopback (`127.0.0.1`) con puerto local reservado durante el arranque. El ciclo de vida del servidor, la ventana y las conexiones de base de datos se coordina desde el backend. SYS-03 añade validación de Host y Origin para las peticiones locales; los detalles de seguridad se describen en `docs/SYS-03-SEGURIDAD.md`.

### 1.4 Persistencia, rutas y distribución

- **Base de datos:** SQLite 3 con `PRAGMA foreign_keys = ON` y `PRAGMA journal_mode = WAL`, salvo que una decisión posterior aprobada cambie esta política.
- **ORM y esquema:** SQLAlchemy 2.0+; esquema gestionado con `create_all` y control de versión mediante `PRAGMA user_version` / scripts incrementales simples. La conveniencia de mantener este mecanismo se revisará en `SYS-01`/`SYS-02` sin introducir Alembic por defecto.
- **Datos de usuario:** carpeta portable con `data/` para base de datos, plantillas y firmas, y `backups/` para respaldos ZIP.
- **Rutas:** centralización en un módulo de utilidades de rutas del backend. En desarrollo se resolverán desde la raíz del proyecto. En producción deberán distinguirse los recursos empaquetados de solo lectura de los datos escribibles ubicados junto al ejecutable, contemplando `sys.frozen`, `sys.executable` y el directorio temporal de recursos de PyInstaller cuando corresponda.
- **Respaldos:** generación mediante `sqlite3.Connection.backup()` y empaquetado `.zip`, evitando la copia simple de una base de datos activa.
- **Distribución prevista:** carpeta portable que contiene el ejecutable y sus recursos/dependencias, más `data/` y `backups/`. La estrategia inicial será validar una distribución tipo carpeta (`onedir`) antes de decidir si conviene ofrecer un único archivo ejecutable.
- **USB:** se mantiene como objetivo de portabilidad, sujeto a pruebas de permisos de escritura, desconexión segura y comportamiento de SQLite/WAL en unidades extraíbles.
- **WebView2:** debe verificarse en las versiones objetivo de Windows. El funcionamiento final no puede depender de descargar componentes de Internet en el momento de uso; el requisito y la estrategia de distribución offline del runtime deben quedar documentados en `SYS-05`.

### 1.5 Requisitos offline y de seguridad de la aplicación

- Toda la interfaz, estilos, scripts, iconos y demás recursos necesarios deben estar incluidos localmente; no usar CDN ni recursos remotos.
- FastAPI/Uvicorn debe escuchar únicamente en la interfaz loopback (`127.0.0.1`), no en `0.0.0.0`.
- El puerto, el origen permitido y la comunicación entre la ventana y la API deben controlarse y documentarse en `SYS-02`.
- La aplicación debe impedir, o gestionar de forma segura, la apertura concurrente de varias instancias sobre la misma base de datos.
- Debe existir cierre ordenado de la ventana, servidor, sesiones y conexiones de base de datos.
- Las credenciales locales se almacenan mediante Argon2id; nunca en texto plano.
- SYS-03 establece una única cuenta administradora local, sesiones en memoria, cookie HttpOnly y protección de peticiones loopback.
- El código de recuperación se muestra una sola vez, se almacena mediante hash y se rota al utilizarlo.
- `.env` es local y debe permanecer fuera del control de versiones. `.env.example` documentará nombres de variables sin valores secretos.
- No se incorporarán telemetría, analítica remota, sincronización cloud ni dependencias de servicios externos.
- La ejecución offline se refiere al uso normal del programa ya distribuido. La preparación de instaladores/prerrequisitos en equipos nuevos deberá resolverse de forma que tampoco requiera conexión durante la instalación o primer arranque.

---

## 2. Estado actual del proyecto

- **Fecha de actualización:** 2026-12-18.
- **Fase prioritaria:** ajuste del registro físico MAE-01/MAE-02 previo a continuar INF-01.
- **Repositorio:** `JoseVMacR4/Gestor-de-Cursos-de-Posgrado`.
- **Ramas de trabajo relevantes:** `main` contiene las entregas integradas; la corrección actual está en `feature/mae-01-folio-vuelta-closure`.
- **Integración de SYS-03:** PR #5, merge commit `8cd4baa9f50a1092326a6517a47d6cddfa63d5ca`.
- **Integración de MAE-01:** PR #9, merge commit `c14829bbb304f18cb8f77322c9b61d65707bbd1c`.
- **Estado de `main`:** SYS-01, la infraestructura SYS-02, la interfaz base, SYS-03, MAE-01 y MAE-02 están integrados. También están integrados los workflows de validación de MAE-01 y MAE-02.
- **Estado local:** no se ha verificado una copia local durante esta actualización documental.
- **Estado de arquitectura:** infraestructura SYS-02 implementada parcialmente; no declarar aceptación integral hasta verificar arranque de escritorio, producción, cierre, empaquetado y operación offline en equipo limpio.

### 2.1 Qué está aprobado

- Cronograma de fases: Fase 1 — 10/12/2026; Fase 2 — 11/01/2027; Fase 3 — 29/01/2027. Las fechas se mantienen como línea base; no se recalcularon en esta actualización.
- Gobernanza (`MODEL_ROL.md`) y guía de documentación (`DOC_GUIDE.md`), que deben consultarse antes de modificar otros documentos.
- Reglas de dominio de jerarquía y numeración descritas en la sección 3.1.
- Arquitectura web local empaquetada como Windows, aprobada el 2026-11-30.
- Requisitos: conservar reglas de negocio y alcance funcional, funcionamiento 100 % offline.

### 2.2 Qué está implementado

**SYS-01 — Modelo de datos y asignación física:** implementado e integrado en `main`. Incluye modelos SQLAlchemy, persistencia SQLite, migraciones incrementales, generación de 200 lados físicos (100 folios con anverso y vuelta) y servicio transaccional de asignación. La adaptación vigente a la distribución oficial y el cierre persistente de remanentes se desarrolla en `feature/mae-01-folio-vuelta-closure`, con migración 0008.

La última ejecución de GitHub Actions (`46488609620`) terminó correctamente: 43 pruebas aprobadas, 0 fallidas; instalación de dependencias y verificación de sintaxis Python también correctas. [Consultar CI](https://github.com/JoseVMacR4/Gestor-de-Cursos-de-Posgrado/actions/runs/46488609620).

**SYS-02 — Arquitectura backend y escritorio:** infraestructura implementada e integrada en `main`: FastAPI, SQLite, servidor local Uvicorn y frontend React/Vite; existe infraestructura de escritorio pywebview. La aceptación integral permanece pendiente de evidencias sobre ejecución de producción, ciclo completo de escritorio, cierre ordenado, empaquetado PyInstaller y funcionamiento offline en un entorno limpio. La compilación frontend no equivale a pruebas de interacción.

**SYS-03 — Seguridad y login local:** implementado, validado e integrado en `main` mediante el PR #5. Incluye cuenta administradora única, Argon2id, setup/login/logout, cambio y recuperación de contraseña, sesiones en memoria, limitación de intentos, auditoría y protección de peticiones loopback. El backend pasó 104 pruebas y el frontend compiló correctamente en CI; el detalle se encuentra en `docs/SYS-03-SEGURIDAD.md`.

**MAE-01 — Registro físico anual:** estructura base implementada e integrada en `main` mediante PR #9 y validada por GitHub Actions. El ajuste actual conserva 200 lados físicos por tomo, presentados como 100 folios con anverso/vuelta, 25 posiciones por lado y cierre de remanentes al registrar informes. Migración 0008 y pruebas específicas en la rama `feature/mae-01-folio-vuelta-closure`; pendiente CI/PR.

**MAE-02 — Consulta de folios y posiciones:** consulta base implementada e integrada en `main` mediante PR #14. El ajuste en curso actualiza la navegación a Libro → Tomo → Folio / vuelta → Posición y distingue estados ocupada, libre y no disponible. La nueva UI, API y pruebas se encuentran en `feature/mae-01-folio-vuelta-closure`, pendientes de validación CI/PR.

### 2.3 Qué está en curso

La corrección del registro físico se desarrolla primero en `feature/mae-01-folio-vuelta-closure`. El cambio debe validarse e integrarse antes de continuar nuevas mejoras de INF-01.

### 2.4 Qué está pendiente

- **Registro físico MAE-01/MAE-02:** validar migración 0008, asignación en anverso/vuelta, cierre de remanentes, consulta y pruebas frontend mediante GitHub Actions; después abrir y revisar PR.
- **INF-01:** PR #27 y PR #28 están integrados en `main`. La siguiente etapa de trabajo continuará una vez que esté fusionado el ajuste del registro físico.
- **Fase 1 — entrega 10/12/2026:** `SYS-01`, `SYS-03`, `MAE-01` y `MAE-02` están implementados e integrados en `main` en el alcance descrito en sus documentos. `SYS-02` tiene infraestructura implementada, pero su aceptación integral de escritorio y distribución aún requiere pruebas específicas. MAE-02 se integró mediante PR #14, merge commit `21ff61fa0a96725774521b612e7cd77d4accd06e`; CI específica y suite backend reportadas como satisfactorias. Las pruebas de interacción del frontend todavía no están configuradas.
- **Fase 2 — entrega 11/01/2027:** `INF-01` Importar Informe Final (`.docx`); `INF-02` Registrar Informe Final; `INF-03` Mostrar Informe Final; `INF-04` Editar Informe Final; `SYS-04` Motor de Respaldo Local.
- **Fase 3 — entrega 29/01/2027:** `CER-01` Motor de Generación PDF de Certificados; `CER-02` Gestión de Datos y Firmas; `CER-03` Exportación Masiva; `SYS-05` Empaquetado y Distribución.

Las tareas se consideran pendientes hasta que exista implementación y pruebas verificables.

### 2.5 Bloqueos y riesgos conocidos

- Para `INF-01`: existe una muestra de Informe Final `.docx` en `Misc_For_Qwen/Modelo Informe Final CR-03 Prueba.docx`; falta analizar su estructura documental.
- Para `CER-01`: se requiere el diseño oficial del certificado, el formato de impresión de cuartillas/libros y las imágenes oficiales de firmas/sellos.
- Para `SYS-05`: validar compatibilidad de pywebview/WebView2 en Windows 10/11, dependencias de empaquetado, rutas de datos y ejecución sin Internet.
- Para uso desde USB: probar permisos, cierre seguro, persistencia y recuperación ante desconexión accidental.

---

## 3. Decisiones aprobadas e historial cronológico

Las decisiones se muestran de más reciente a más antigua. Las decisiones históricas sustituidas se conservan para trazabilidad; no deben interpretarse como configuración vigente cuando contradigan una decisión posterior.

### [2026-12-18] Adecuación del registro físico a folio y vuelta

- **Regla institucional:** cada tomo tiene 200 lados físicos agrupados en 100 folios numerados con anverso y vuelta. Cada lado contiene 25 espacios; el anverso muestra 1–25 y la vuelta 26–50.
- **Asignación:** un informe continúa de anverso a vuelta y luego al folio siguiente. El siguiente informe comienza en el siguiente lado físico después del último utilizado.
- **Cierre:** las posiciones sobrantes del último lado de un informe quedan cerradas/no disponibles y no se reutilizan.
- **Compatibilidad:** se conservan los 200 registros de lados y sus identificadores. La migración 0008 añade `folio_slots.is_closed` y reconstruye los cierres históricos a partir de las asignaciones.
- **Rama:** `feature/mae-01-folio-vuelta-closure`.
- **Estado:** IMPLEMENTACIÓN EN CURSO; pendiente de GitHub Actions, PR y merge.

---

### [2026-12-07] Implementación, validación local, CI e integración de MAE-01 — Registro físico anual

- **Alcance aprobado:** inicialización automática del Libro correspondiente al año actual y su primer Tomo; consulta autenticada y de solo lectura de libros, tomos, folios y posiciones. No se incorporó CRUD manual de libros o tomos.
- **Reglas físicas:** cada Tomo contiene 200 lados físicos agrupados en 100 folios numerados, cada uno con anverso y vuelta; cada lado contiene 25 posiciones. La inicialización es idempotente y crea un Libro separado al cambiar el año.
- **Implementación:** `backend/src/services/physical_registry.py`, ruta `GET /api/physical-registry/books`, inicialización durante el arranque de FastAPI y pruebas en `tests/backend/test_physical_registry.py`.
- **Validación local realizada por el usuario:** 3 pruebas específicas y 107 pruebas del backend aprobadas; 3 advertencias deprecadas de Starlette/FastAPI, sin fallos.
- **CI:** GitHub Actions [ejecución #47847139149](https://github.com/JoseVMacR4/Gestor-de-Cursos-de-Posgrado/actions/runs/47847139149) — SUCCESS. Las 3 pruebas específicas de `test_physical_registry.py` y la suite completa del backend (107 pruebas) pasaron; se registraron 3 advertencias deprecadas de Starlette/FastAPI y ningún fallo. El flujo se integró mediante PR #11.
- **Rama:** `feature/mae-01-auto-physical-registry`. **PR:** #9. **Merge commit:** `c14829bbb304f18cb8f77322c9b61d65707bbd1c`.
- **Estado:** IMPLEMENTADO, VALIDADO LOCALMENTE, VALIDADO EN CI E INTEGRADO EN `main`.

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

### [2026-11-30] Arquitectura web local empaquetada como aplicación Windows

- **Contexto:** el usuario desea sustituir la interfaz PySide6 por una interfaz web que pueda ejecutarse como programa Windows `.exe`, con ventana propia y funcionamiento 100 % offline.
- **Opciones consideradas:** aplicación web local en ventana propia, navegador convencional o solución híbrida con Electron.
- **Elegida:** aplicación web local empaquetada en ventana nativa Windows (pywebview).
- **Stack aprobado:** React + TypeScript + Vite; Python 3.12 + FastAPI + Uvicorn; SQLite 3 + SQLAlchemy 2.0+; python-docx; ReportLab; bcrypt o argon2-cffi; python-dotenv; pywebview; PyInstaller 6.x; pytest; Vitest; Ruff.
- **Motivo:** modernizar la interfaz y conservar Python como núcleo de negocio, el almacenamiento local y la distribución portable/offline.
- **Condiciones obligatorias:** conservar las reglas de negocio y el alcance; 100 % offline; API limitada a loopback.
- **Archivos afectados:** `PROJECT_CONTEXT.md` y `DECISIONS.md`.
- **Implementación:** no implica código implementado.
- **Tests añadidos:** no aplica, decisión arquitectónica.
- **Aprobada por:** usuario.
- **Registro en `DECISIONS.md`:** existente.
- **Commit que incorpora el registro:** `81e3c27f9344ea26687ec7330198831e8f64de70`.
- **Reversibilidad:** requiere nueva decisión aprobada, preferentemente antes de consolidar `SYS-02`.

### [2026-11-24] Reglas de jerarquía de registro y secuencia interna (impresión actualizada el 2026-12-14)

- **Contexto:** cada libro corresponde a un año y se divide en tomos. Cada tomo contiene 200 lados físicos agrupados en 100 folios con anverso y vuelta; cada lado contiene 25 espacios, equivalente a 5.000 espacios por tomo. Cada informe debe iniciar en el primer folio vacío, sin reutilizar huecos sobrantes de folios de informes anteriores.
- **Opciones consideradas:** numeración global continua sin reinicio frente a numeración correlativa (`1..N`) reiniciada por informe con conteo de posiciones/huecos no reutilizables.
- **Regla interna que permanece vigente:** cada informe ordena correlativamente desde `1` hasta el total de personas (`1` = profesor principal, luego demás profesores, luego cursistas), ocupando posiciones físicas consecutivas a partir del primer folio vacío. Los espacios sobrantes del último folio ocupado quedan vacíos/no ocupables para otros informes.
- **Regla de impresión del 2026-12-14 (sustituida el 2026-12-18):** el correlativo interno no se imprime. La regla vigente muestra 1..25 en el anverso y continúa 26..50 en la vuelta del mismo folio; al comenzar el siguiente folio vuelve a 1.
- **Archivos afectados en el registro original:** `PROJECT_CONTEXT.md`, `DECISIONS.md`.
- **Tests añadidos:** No; definición de reglas de dominio.
- **Aprobada por:** Usuario.
- **Commit:** pendiente en el registro original.
- **Reversibilidad:** cualquier cambio de la secuencia interna o de las reglas de asignación requiere nueva aprobación. La regla de impresión vigente se documenta en la decisión del 2026-12-14.

### [2026-11-24] Selección tecnológica anterior — sustituida por decisión del 2026-11-30

- **Contexto:** se requería una aplicación de escritorio local con login y respaldos locales, importación de informes `.docx`, emisión masiva de certificados PDF y empaquetado ejecutable/portable.
- **Selección original:** PySide6 para interfaz, Python 3.12, SQLite + SQLAlchemy, python-docx, ReportLab, PyInstaller, `.venv`, `.env`, rutas portables y respaldos mediante `sqlite3.Connection.backup()`.
- **Motivo original:** interfaz de escritorio nativa y distribución local monousuario.
- **Estado actual:** la elección de PySide6 queda **históricamente registrada, pero sustituida** por la arquitectura web local aprobada el 2026-11-30. Se conservan las demás decisiones compatibles: Python, SQLite/SQLAlchemy, procesamiento documental, PDF, aislamiento de dependencias, rutas locales y respaldos.
- **Archivos afectados en el registro original:** `PROJECT_CONTEXT.md`, `DECISIONS.md`.
- **Aprobada por:** Usuario en la fecha original; la sustitución posterior también fue aprobada por el usuario.

---

## 4. Sugerencias no implementadas / backlog

Las siguientes ideas estaban registradas como no aprobadas y continúan fuera del alcance, salvo nueva aprobación expresa:

- [ ] Validación de certificados mediante código QR local con hash de verificación — propuesta el 2026-11-24; no aprobada por quedar fuera del alcance presupuestado inicial.
- [ ] Interfaz avanzada de consulta/exportación de bitácora de auditoría — propuesta el 2026-11-24; no aprobada. Se mantiene únicamente el registro ligero automático en `audit_log` para no ampliar el alcance de Fase 1.

No incorporar nuevas funcionalidades por iniciativa propia. Toda ampliación debe registrarse y aprobarse antes de implementarse.

---

## 5. Convenciones y criterios técnicos

### 5.1 Entornos y dependencias

- Backend Python: entorno virtual `.venv` obligatorio para desarrollo, pruebas y empaquetado. Nunca usar el intérprete global.
- Mantener dependencias Python fijadas en archivos de requisitos (`requirements.txt` y, cuando proceda, `requirements-dev.txt`).
- Frontend: dependencias declaradas y fijadas en `frontend/package.json` y el archivo de lock correspondiente. Las dependencias se instalan para desarrollo/compilación; no se requieren en el equipo usuario final.
- `.env` debe estar ignorado por Git. Mantener `.env.example` sin secretos reales.
- No incluir contraseñas, claves, datos personales reales ni secretos en el repositorio.

### 5.2 Idioma y nomenclatura

- Código, nombres de variables, funciones, clases, modelos, tablas, rutas API y tipos: inglés.
- Documentación, mensajes de commit, mensajes de usuario, logs visibles e interfaz: español.
- Mantener consistencia entre nombres del frontend, esquemas API y modelos del backend.

### 5.3 Ramas y commits

- Conventional Commits: `feat:`, `fix:`, `docs:`, `refactor:`, `test:`, entre otros prefijos compatibles.
- Ramas de trabajo: `feature/<id-req>-descripcion` (ejemplo: `feature/sys-01-database-model`).
- Prohibido hacer commits directos a `main` sin autorización explícita.
- Antes de trabajar, confirmar rama activa, estado del árbol de trabajo y último commit.

### 5.4 Pruebas y calidad

- Backend: pruebas unitarias y de integración con `pytest` para cada requerimiento nuevo.
- Frontend: pruebas apropiadas con `Vitest` para componentes y lógica relevante.
- Ejecutar las pruebas correspondientes antes de considerar terminado un requerimiento.
- Ruff para linting y formateo de Python.
- Mantener tipado estático básico en Python con type hints y tipado estricto/consistente en TypeScript.
- No declarar un requerimiento terminado sin evidencias de pruebas satisfactorias.

### 5.5 Separación de responsabilidades

- React no contiene reglas de negocio críticas ni accede directamente a SQLite.
- FastAPI valida las solicitudes y delega las operaciones de dominio en servicios del backend.
- Los servicios de negocio no deben depender de componentes visuales ni de pywebview.
- Los modelos SQLAlchemy representan persistencia; los esquemas de API representan contratos de entrada/salida.
- La interfaz se comunica con el backend por la API local definida en `SYS-02`.
- La lógica de asignación de folios, números y posiciones debe residir en servicios Python y contar con pruebas de dominio.

### 5.6 Estructura de carpetas de referencia

La siguiente estructura es la base propuesta y aprobada a nivel arquitectónico. Los nombres definitivos de módulos y archivos se concretarán en `SYS-02`; no implica que ya existan en el repositorio.

```text
Gestor-de-Cursos-de-Posgrado/
│
├── frontend/
│   ├── src/
│   │   ├── components/
│   │   ├── pages/
│   │   ├── layouts/
│   │   ├── services/
│   │   ├── hooks/
│   │   ├── types/
│   │   └── styles/
│   ├── public/
│   ├── package.json
│   ├── package-lock.json
│   └── vite.config.ts
│
├── backend/
│   └── src/
│       ├── api/
│       │   ├── routes/
│       │   └── dependencies/
│       ├── models/
│       ├── schemas/
│       ├── services/
│       ├── core/
│       └── utils/
│
├── desktop/
│   ├── main.py
│   └── window.py
│
├── tests/
│   ├── backend/
│   └── frontend/
│
├── docs/
├── scripts/
├── requirements.txt
├── requirements-dev.txt
├── .env.example
├── .gitignore
├── PROJECT_CONTEXT.md
├── DECISIONS.md
└── README.md
```

### 5.7 Organización de datos en producción

```text
GestorCursos/
├── GestorCursos.exe
├── data/
│   ├── gestor_cursos.db
│   ├── templates/
│   └── signatures/
├── backups/
└── _internal/   (o estructura equivalente de recursos empaquetados)
```

La estructura concreta puede variar según PyInstaller y pywebview. Debe garantizarse que los datos escribibles (`data/`, `backups/`) no queden dentro de una ubicación temporal de extracción ni se pierdan al actualizar el ejecutable. Los recursos de solo lectura pueden empaquetarse por separado.

### 5.8 Qué no tocar sin aprobación explícita

- Archivos de gobernanza: `MODEL_ROL.md`, `DOC_GUIDE.md` y cualquier `SYSTEM_PROMPT` del proyecto.
- `.env`, secretos y credenciales reales.
- `.venv/` y entornos locales.
- Configuración de empaquetado y distribución.
- Rama `main` y commits directos a ella.
- Reglas de dominio aprobadas en la sección 3.
- Alcance funcional, cronograma y requerimientos aprobados.

Cualquier cambio en estos elementos requiere seguir el protocolo de aprobación del proyecto.

---

## 6. Cómo retomar el proyecto — instrucciones para el próximo modelo/desarrollador

1. Leer este archivo completo antes de proponer o ejecutar cualquier tarea.
2. Leer `DECISIONS.md` para consultar el detalle y el historial de decisiones.
3. Leer `MODEL_ROL.md` y `DOC_GUIDE.md` antes de actuar. No modificarlos sin autorización. No se encontró un archivo `SYSTEM_PROMPT` en el árbol revisado.
4. Confirmar el estado real del proyecto con el usuario o mediante revisión del repositorio disponible: requerimientos implementados, tareas en curso, rama, cambios sin commit y último commit. No asumir que el registro del 2026-11-24 sigue vigente.
5. Distinguir siempre entre decisiones **aprobadas**, tareas **diseñadas**, tareas **implementadas** y tareas **probadas**. Una aprobación arquitectónica no significa que exista código funcional.
6. No ejecutar cambios, instalar dependencias, generar código ni modificar archivos del repositorio hasta que el protocolo del proyecto indique que corresponde y el usuario haya aprobado el paso necesario.
7. Mantener intactas las reglas de negocio y el alcance funcional, salvo nueva aprobación expresa.
8. Garantizar que las decisiones de implementación respeten el funcionamiento 100 % offline.
9. Antes de comenzar un requerimiento, confirmar su estado real y verificar si existen avances previos. No duplicar trabajo ya realizado.
10. Después de cada decisión o requerimiento implementado, actualizar la documentación aplicable, registrar pruebas y solicitar las aprobaciones previstas por el protocolo.

### Próxima acción conocida

Siguiente requerimiento funcional pendiente: `INF-02 — Registrar Informe Final`, una vez concluida la revisión e integración de la rama visual aprobada. INF-01 ya está integrado en `main`; reutilizar `report_service.py` y las reglas de asignación física existentes, sin duplicar el servicio transaccional.

---

**Fin de PROJECT_CONTEXT.**


## 7. Matriz de estado y criterio de finalización

La matriz detallada se mantiene en [`docs/MATRIZ-TRAZABILIDAD.md`](docs/MATRIZ-TRAZABILIDAD.md). Un requerimiento solo se considera terminado cuando su implementación está integrada, los criterios aplicables están verificados y existe evidencia de pruebas. La compilación del frontend acredita construcción estática, no interacción ni recorridos de usuario.

## 8. Estrategia de pruebas frontend

La estrategia y cobertura se describen en [`docs/PRUEBAS-FRONTEND.md`](docs/PRUEBAS-FRONTEND.md). El frontend dispone de Vitest, React Testing Library, MSW y Playwright como dependencias de desarrollo. Los comandos son `npm test`, `npm run test:e2e` y `npm run build`. La rama INF-01 añade pruebas de importación, revisión, guardado y recuperación de borradores; consultar los runs de GitHub Actions antes de declarar una validación completa.


## 9. Estado de INF-01 integrado en main

- **Rama:** `feature/inf-01-cr03-docx-import`.
- **Base:** `main` en el commit `3d9cf88df6a8067b477becb943e1b4fd4870108d`.
- **Alcance:** lectura local de CR-03 DOCX, vista previa editable, creación de borradores, listado, recuperación y actualización de borradores.
- **Regla del formato:** las 30 filas del modelo oficial son solo espacios ilustrativos; no limitan el número de profesores o cursistas. El parser procesa todas las filas pobladas.
- **Regla física:** la vista previa y los borradores no asignan libro, tomo, folio ni posición. INF-02 conserva el registro definitivo.
- **Dependencias runtime añadidas:** `python-docx` y `python-multipart`; ambas se ejecutan localmente y no requieren servicios externos.
- **Pruebas backend:** 125 aprobadas en CI `47893466376`.
- **Pruebas frontend:** 24 Vitest, 4 E2E y compilación aprobadas en CI `47893466362`.
- **Documentación:** `docs/INF-01-IMPORTACION-CR03.md`, `docs/api.md`, `docs/PRUEBAS-FRONTEND.md`, `docs/MATRIZ-TRAZABILIDAD.md`, `MANUAL_USUARIO.md` y `README.md`.
- **Estado:** integrado en `main`; las mejoras visuales posteriores se desarrollan en una rama separada.


## Estado de mejoras visuales — UI moderna y fluida (2026-12-10)

- Rama de trabajo: `feature/ui-modern-fluid`, basada en el commit de `main` posterior al merge de INF-01.
- Alcance aprobado: navegación/transiciones, superficies, botones/formularios, registro físico, informes CR-03, accesibilidad y responsive.
- Implementado en la primera iteración:
  - tokens CSS de movimiento con duraciones cortas y curva de aceleración compartida;
  - entrada animada de pantallas y elementos de consulta;
  - indicador animado de navegación activa;
  - microinteracciones para tarjetas, botones, campos y paneles;
  - animación escalonada de las posiciones del folio;
  - regla global `prefers-reduced-motion`;
  - zona de arrastre y selección convencional de archivos DOCX para INF-01;
  - accesos directos desde Inicio a Registro físico e Informes CR-03; Certificados continúa como área prevista, sin acción ni flujo inventado.
- Se mantiene la paleta y estructura funcional existentes; no se incorporan dependencias externas, CDN ni fuentes remotas. La consulta del registro continúa siendo estrictamente de solo lectura.
- Se corrigió el texto de Inicio para reflejar que INF-01 ya está disponible.
- El workflow frontend se amplió para ejecutar en ramas `feature/ui-*`.
- CI de la rama: ejecución `48610868957` — SUCCESS, incluyendo pruebas Vitest, Playwright E2E y compilación. La corrección del selector de navegación quedó validada en ese run.
- Iteración adicional implementada: resumen visual global y por folio con porcentaje de ocupación; fecha de creación de borradores CR-03; acciones accesibles que identifican cada informe y anuncian el estado de apertura; estados de carga y controles deshabilitados durante operaciones. La suite conserva 29 pruebas Vitest y 5 E2E; la validación más reciente de accesibilidad está pendiente de CI.
- CI `48617356182` validó 29 pruebas Vitest, 5 recorridos E2E y compilación TypeScript/Vite, incluidos el indicador de ocupación por folio, los metadatos de borradores y el recorrido móvil de 360 px.
- No se ha creado PR ni se ha integrado la rama visual en `main`.
- Reglas de negocio, lectura exclusiva del registro físico y funcionamiento offline no se modifican.
