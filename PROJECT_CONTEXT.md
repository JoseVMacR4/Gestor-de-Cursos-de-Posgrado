# PROJECT_CONTEXT — Estado y cronología del desarrollo

> Documento vivo. Se actualiza tras cada decisión aprobada o cambio de estado confirmado.
>
> Propósito: permitir que cualquier modelo o desarrollador retome el proyecto conociendo qué se decidió, qué se implementó, qué está pendiente y cuáles son las reglas que no deben alterarse.
>
> **Nota sobre el estado:** la arquitectura web local fue aprobada por el usuario el 2026-11-30. El usuario indicó que el estado operativo del proyecto había cambiado, pero todavía no ha proporcionado el detalle de esos cambios. Por eso, los datos de avance del repositorio, rama, commits y requerimientos implementados quedan expresamente pendientes de confirmación. No deben inferirse a partir del estado histórico del 2026-11-24.

---

## 1. Resumen del proyecto

- **Nombre:** Sistema de Gestión de Cursos de Posgrado (`Gestor-de-Cursos-de-Posgrado`).
- **Objetivo:** Aplicación de escritorio local, construida con tecnologías web, para centralizar el registro de libros, tomos, folios y números operativos de cursos de posgrado; importar y gestionar informes finales `.docx`; y automatizar la generación y exportación masiva de certificados PDF.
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
| Procesamiento DOCX | python-docx 1.1+ | Lectura y análisis de informes finales para `INF-01` |
| Generación PDF | ReportLab 4.2+ | Certificados, maquetación de impresión y exportación masiva |
| Hash de contraseñas | bcrypt o argon2-cffi | Almacenamiento seguro de credenciales locales; algoritmo concreto pendiente de fijar en `SYS-03` |
| Configuración | python-dotenv | Carga de configuración local durante desarrollo; no almacenar secretos reales en el repositorio |
| Empaquetado | PyInstaller 6.x | Distribución del backend, el contenedor de escritorio y recursos requeridos |
| Pruebas backend | pytest | Pruebas unitarias y de integración de Python |
| Pruebas frontend | Vitest | Pruebas de componentes y lógica frontend |
| Calidad Python | Ruff | Linting y formateo de Python |

**Importante sobre frontend y runtime:** React, TypeScript, Vite y sus dependencias se utilizan para desarrollar y compilar la interfaz. La aplicación distribuida debe incluir los recursos frontend ya compilados; el usuario final no debe necesitar Node.js, npm ni conexión a Internet para ejecutar el programa.

### 1.2 Componentes conservados y sustituidos

- **Se sustituye:** PySide6 como tecnología de interfaz gráfica.
- **Se incorpora:** React, TypeScript, Vite, FastAPI, Uvicorn y pywebview.
- **Se conserva:** Python 3.12, SQLite 3, SQLAlchemy 2.0+, python-docx, ReportLab, bcrypt/argon2-cffi como alternativa de hashing, python-dotenv y PyInstaller 6.x.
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

La selección exacta del mecanismo para servir los archivos compilados de React, el ciclo de vida del servidor Uvicorn, la elección del puerto local, la política CORS/origen y el mecanismo de cierre coordinado deben detallarse en `SYS-02`. La solución deberá mantener el servicio limitado a la propia máquina (`127.0.0.1`) y evitar exponer la API a la red local.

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
- Las credenciales locales se almacenarán mediante hash seguro; nunca en texto plano.
- `.env` es local y debe permanecer fuera del control de versiones. `.env.example` documentará nombres de variables sin valores secretos.
- No se incorporarán telemetría, analítica remota, sincronización cloud ni dependencias de servicios externos.
- La ejecución offline se refiere al uso normal del programa ya distribuido. La preparación de instaladores/prerrequisitos en equipos nuevos deberá resolverse de forma que tampoco requiera conexión durante la instalación o primer arranque.

---

## 2. Estado actual del proyecto

- **Fecha de actualización de este documento:** 2026-11-30.
- **Fase planificada según el último contexto disponible:** Fase 1 — Diseño y arquitectura.
- **Estado operativo real:** pendiente de actualización por el usuario. El usuario indicó que el estado del proyecto cambió desde el último registro, pero todavía no especificó qué funcionalidades, archivos, ramas, commits o tareas avanzaron.
- **Estado de la decisión arquitectónica:** aprobada el 2026-11-30; todavía no debe confundirse con implementación técnica completada.
- **Rama activa actual:** pendiente de confirmar. El último registro histórico disponible indicaba `main`, pero no debe asumirse que sigue siendo la rama activa.
- **Último commit actual:** pendiente de confirmar. El último contexto solo registraba como antecedente la inicialización de la documentación base y la definición del stack tecnológico, sin hash.

### 2.1 Qué está aprobado

- Planificación PERT y cronograma por fases registrados en el contexto anterior:
  - Fase 1: 10/12/2026.
  - Fase 2: 11/01/2027.
  - Fase 3: 29/01/2027.
  - Estas fechas se conservan como línea base histórica; el impacto del cambio de arquitectura sobre el cronograma está pendiente de revisar y no se han recalculado.
- Gobernanza del asistente (`MODEL_ROL.md`) y guía de documentación (`DOC_GUIDE.md`), cuya existencia fue declarada en el contexto original. Deben consultarse antes de modificar otros documentos.
- Reglas de jerarquía de registro y numeración por informe descritas en la sección 3.1.
- Arquitectura tecnológica web local empaquetada como aplicación Windows, aprobada por el usuario el 2026-11-30.
- Condiciones expresas del usuario: conservar todas las reglas de negocio, mantener el alcance funcional y garantizar funcionamiento 100 % offline.

### 2.2 Qué está implementado

**Pendiente de confirmar por el usuario.** No se debe afirmar que una funcionalidad está implementada, probada o integrada sin revisar el repositorio/archivos actuales o recibir confirmación explícita.

### 2.3 Qué está en curso

**Pendiente de confirmar por el usuario.** Antes de iniciar cualquier requerimiento, solicitar o revisar el estado real de trabajo, la rama activa, los cambios locales y el último commit.

### 2.4 Qué está pendiente según la planificación anterior

Estas tareas provienen del último contexto disponible y deben cotejarse con el avance real antes de tratarlas como pendientes definitivas.

- **Fase 1 — fecha planificada 10/12/2026:**
  - `SYS-01` Modelado de Base de Datos.
  - `SYS-02` Arquitectura del Proyecto.
  - `SYS-03` Seguridad y Login Local.
  - `MAE-01` CRUD Libros de Registro y tomos asociados.
  - `MAE-02` CRUD Folios Operativos y números/posiciones asociados.
- **Fase 2 — fecha planificada 11/01/2027:**
  - `INF-01` Importar Informe Final (`.docx`).
  - `INF-02` Registrar Informe Final.
  - `INF-03` Mostrar Informe Final.
  - `INF-04` Editar Informe Final.
  - `SYS-04` Motor de Respaldo Local (`.zip` con `sqlite3.Connection.backup()`).
- **Fase 3 — fecha planificada 29/01/2027:**
  - `CER-01` Motor de Generación PDF de Certificados.
  - `CER-02` Gestión de Datos y Firmas de Certificados.
  - `CER-03` Exportación Masiva de Certificados.
  - `SYS-05` Empaquetado y Distribución Ejecutable/Portable.

### 2.5 Bloqueos y riesgos conocidos

- Para `INF-01`: se requiere una muestra real de Informe Final `.docx` para mapear su estructura y extraer profesor principal, demás profesores y cursistas.
- Para `CER-01`: se requiere el diseño oficial del certificado, el formato de impresión de cuartillas/libros y las imágenes oficiales de firmas/sellos.
- Para `SYS-05`: validar compatibilidad de pywebview/WebView2 en Windows 10/11, dependencias de empaquetado, rutas de datos y ejecución sin Internet.
- Para uso desde USB: probar permisos, cierre seguro, persistencia y recuperación ante desconexión accidental.
- Para el estado general: falta recibir del usuario la actualización del avance real del proyecto.

---

## 3. Decisiones aprobadas e historial cronológico

Las decisiones se muestran de más reciente a más antigua. Las decisiones históricas sustituidas se conservan para trazabilidad; no deben interpretarse como configuración vigente cuando contradigan una decisión posterior.

### [2026-11-30] Arquitectura web local empaquetada como aplicación Windows

- **Contexto:** el usuario desea sustituir la interfaz PySide6 por una interfaz web que pueda ejecutarse como programa Windows `.exe`, con ventana propia y funcionamiento 100 % offline.
- **Opciones consideradas:**
  - A: aplicación web local empaquetada, con ventana propia de escritorio.
  - B: aplicación web local abierta directamente en Chrome/Edge.
  - C: aplicación web y aplicación de escritorio híbrida con Electron.
- **Elegida:** opción A.
- **Stack aprobado:** React + TypeScript + Vite; Python 3.12 + FastAPI + Uvicorn; SQLite 3 + SQLAlchemy 2.0+; python-docx; ReportLab; bcrypt o argon2-cffi; python-dotenv; pywebview; PyInstaller 6.x; pytest; Vitest; Ruff.
- **Motivo:** modernizar la interfaz y facilitar su evolución, conservando Python como núcleo de negocio, el almacenamiento local y la capacidad de distribución portable/offline.
- **Condiciones obligatorias:**
  - Mantener todas las reglas de negocio previamente aprobadas.
  - Mantener el alcance funcional; esta decisión no autoriza funcionalidades adicionales ni elimina requerimientos existentes.
  - Funcionamiento 100 % offline.
  - La API local no debe exponerse a la red; el diseño deberá limitarla a loopback.
- **Archivos afectados:** este `PROJECT_CONTEXT.md` incorpora la arquitectura aprobada. El registro correspondiente en `DECISIONS.md` queda pendiente de actualización documental.
- **Implementación:** no se declara código implementado por el hecho de aprobar la arquitectura.
- **Tests añadidos:** No; se trata de una decisión arquitectónica.
- **Aprobada por:** Usuario.
- **Commit:** no aplica todavía / pendiente si la documentación se integra posteriormente en el repositorio.
- **Reversibilidad:** posible mediante una nueva decisión aprobada, preferentemente antes de consolidar `SYS-02` y desarrollar módulos dependientes.

### [2026-11-24] Reglas de jerarquía de registro y numeración por informe

- **Contexto:** cada libro corresponde a un año y se divide en tomos. Cada tomo contiene 200 folios por defecto; cada folio es una cuartilla física de 25 espacios, equivalente a 5.000 espacios por tomo. Cada informe debe iniciar en el primer folio vacío, sin reutilizar huecos sobrantes de folios de informes anteriores.
- **Opciones consideradas:** numeración global continua sin reinicio frente a numeración correlativa (`1..N`) reiniciada por informe con conteo de posiciones/huecos no reutilizables.
- **Elegida:** cada informe numera correlativamente desde `1` hasta el total de personas (`1` = profesor principal, luego demás profesores, luego cursistas), ocupando posiciones consecutivas en folios de 25 espacios a partir del primer folio vacío. Los espacios sobrantes del último folio ocupado quedan vacíos/no ocupables para otros informes, manteniendo el seguimiento de posiciones y cuartillas para su posterior impresión física.
- **Archivos afectados en el registro original:** `PROJECT_CONTEXT.md`, `DECISIONS.md`.
- **Tests añadidos:** No; definición de reglas de dominio.
- **Aprobada por:** Usuario.
- **Commit:** pendiente en el registro original.
- **Reversibilidad:** ajustar reglas del servicio de asignación antes de consolidar los módulos dependientes, mediante nueva aprobación.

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
3. Leer `MODEL_ROL.md`, `DOC_GUIDE.md` y el `SYSTEM_PROMPT`/protocolo vigente antes de actuar. No modificarlos sin autorización.
4. Confirmar el estado real del proyecto con el usuario o mediante revisión del repositorio disponible: requerimientos implementados, tareas en curso, rama, cambios sin commit y último commit. No asumir que el registro del 2026-11-24 sigue vigente.
5. Distinguir siempre entre decisiones **aprobadas**, tareas **diseñadas**, tareas **implementadas** y tareas **probadas**. Una aprobación arquitectónica no significa que exista código funcional.
6. No ejecutar cambios, instalar dependencias, generar código ni modificar archivos del repositorio hasta que el protocolo del proyecto indique que corresponde y el usuario haya aprobado el paso necesario.
7. Mantener intactas las reglas de negocio y el alcance funcional, salvo nueva aprobación expresa.
8. Garantizar que las decisiones de implementación respeten el funcionamiento 100 % offline.
9. Antes de comenzar `SYS-01`, confirmar el estado actual y verificar si existen avances previos de modelado de datos. No duplicar trabajo ya realizado.
10. Después de cada decisión o requerimiento implementado, actualizar la documentación aplicable, registrar pruebas y solicitar las aprobaciones previstas por el protocolo.

### Próxima acción conocida

**Actualizar el estado operativo real con el usuario.** El usuario indicó que el estado del proyecto cambió respecto al registro anterior, pero todavía no ha facilitado los detalles. Antes de decidir el siguiente requerimiento, se debe solicitar/revisar esa información. Una vez aclarada, cotejar las secciones 2.2–2.4 y determinar el siguiente paso conforme al protocolo de aprobación.

---

**Fin de PROJECT_CONTEXT.**
