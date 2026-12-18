# Gestor de Actividades de Superación Profesional

Aplicación local para consultar el registro físico de actividades de posgrado e importar informes finales CR-03 como borradores. El registro definitivo y los certificados se desarrollan en fases posteriores.

## Identidad institucional

En la pantalla de acceso se muestra la Facultad de Ciencias Médicas «Mariana Grajales Cuello» y el Departamento de Investigación y Posgrado. Después de iniciar sesión, la aplicación se identifica como **Gestor de Actividades de Superación Profesional**. La interfaz utiliza azul `#0097E6` y morado `#291673`.

## Estado actual

El proyecto está en desarrollo. La interfaz permite autenticarse, consultar el registro físico mediante la jerarquía Libro → Tomo → Folio → Posición e importar/revisar documentos CR-03 para guardarlos como borradores. INF-01 está integrado en `main` mediante los PR #20, #27 y #28; las últimas correcciones del flujo CR-03 y sus validaciones están incorporadas. La rama `feature/mae-01-folio-vuelta-closure` implementa la distribución oficial de folio/vuelta y el cierre persistente de posiciones sobrantes; está pendiente de validación en GitHub Actions.

| Requerimiento | Estado |
|---|---|
| SYS-01 — Modelo de datos | Implementado, probado e integrado |
| SYS-02 — Arquitectura | Infraestructura implementada; aceptación integral de escritorio/producción pendiente |
| SYS-03 — Seguridad y login local | Implementado, probado e integrado |
| MAE-01 — Inicialización del registro físico | Implementado, probado e integrado |
| MAE-02 — Consulta de folios y posiciones | Implementado, probado e integrado; pruebas automatizadas de interacción frontend incorporadas |
| INF-01 — Importar Informe Final | Implementado, validado e integrado mediante PR #20 |
| INF-02 — Registrar Informe Final | Parcialmente preparado en backend; flujo completo pendiente |
| INF-03 — Mostrar/consultar Informe Final | Pendiente |
| INF-04 — Editar Informe Final | Pendiente |
| SYS-04 — Respaldo local ZIP | Pendiente |
| CER-01 — Generación de certificados PDF | Pendiente |
| CER-02 — Datos y firmas de certificados | Pendiente |
| CER-03 — Exportación masiva de certificados | Pendiente |
| SYS-05 — Empaquetado y distribución | Pendiente |

La matriz completa y sus evidencias están en [docs/MATRIZ-TRAZABILIDAD.md](docs/MATRIZ-TRAZABILIDAD.md).

## Alcance y reglas fundamentales

- Aplicación local para Windows, con interfaz web dentro de una ventana de escritorio como objetivo de distribución.
- Funcionamiento 100 % offline durante el uso: sin servicios remotos, CDN ni APIs de Internet.
- API local limitada a 127.0.0.1.
- Un Libro corresponde a un año.
- Cada Tomo contiene 200 lados físicos: anverso y vuelta de 100 folios numerados.
- Cada lado contiene 25 posiciones. El anverso muestra 1–25 y la vuelta muestra 26–50.
- Los espacios sobrantes del lado donde termina un informe quedan cerrados/no disponibles; no se reutilizan ni aparecen como libres.
- En el acceso se identifica la Facultad de Ciencias Médicas «Mariana Grajales Cuello» y el Departamento de Investigación y Posgrado.
- El registro físico se inicializa automáticamente; MAE-01/MAE-02 no ofrecen CRUD manual.
- La consulta MAE-02 es autenticada y de solo lectura.
- No se incorporan módulos independientes de Cursos, Profesores o Cursistas en el alcance actual.
- Se conservan las reglas de registro y protección de informes aprobadas en SYS-01.

## Arquitectura y tecnologías

| Componente | Tecnología |
|---|---|
| Frontend | React + TypeScript + Vite |
| Backend/API | Python 3.12 + FastAPI + Uvicorn |
| Persistencia | SQLite 3 + SQLAlchemy |
| Escritorio | pywebview |
| Empaquetado previsto | PyInstaller |
| Procesamiento de documentos Word | python-docx + LibreOffice Writer para convertir .doc heredado localmente + python-multipart |
| PDF previsto | ReportLab |
| Seguridad | Argon2id (argon2-cffi) |
| Pruebas backend | pytest |
| Pruebas frontend | Vitest, React Testing Library, MSW y Playwright |
| Calidad Python | Ruff |

Los archivos `.docx` se procesan localmente con python-docx. Los `.doc` heredados se convierten primero a DOCX con LibreOffice Writer instalado localmente; no se requiere Internet ni se envían documentos a servicios externos. La versión empaquetada deberá incluir LibreOffice Writer o configurar su ruta local como parte del alcance SYS-05. Las dependencias de frontend para pruebas son exclusivas de desarrollo. El empaquetado final y la ejecución offline en un equipo limpio siguen pendientes de aceptación.

## Requisitos para desarrollo

- Windows 10/11.
- Python 3.12 disponible como py -3.12.
- Node.js y npm compatibles con el proyecto.
- Git.

## Preparación del entorno

Desde la raíz del repositorio:

~~~powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r backend\requirements-dev.txt
~~~

Instala las dependencias frontend:

~~~powershell
cd frontend
npm ci
cd ..
~~~

Si todavía no existe un package-lock.json actualizado para el checkout, usa npm install y conserva el lockfile generado.

## Ejecución en desarrollo

Desde la raíz:

~~~powershell
.\scripts\dev.ps1
~~~

El script inicia el backend y Vite. Abre la dirección local indicada por el script (habitualmente http://127.0.0.1:5173). Para detener los procesos, pulsa Ctrl+C en la terminal.

La base de datos se almacena localmente. La variable GESTOR_POSGRADO_DATA_DIR permite indicar la carpeta de datos cuando el entorno de desarrollo la utiliza.

Este procedimiento ejecuta la aplicación en modo desarrollo; no equivale al ejecutable de escritorio final.

## Validaciones disponibles actualmente

Backend:

~~~powershell
.\.venv\Scripts\python.exe -m pytest tests\backend
~~~

Frontend — compilación y comprobación TypeScript:

~~~powershell
cd frontend
npm run build
~~~

Las pruebas frontend se ejecutan mediante Vitest, React Testing Library, MSW y Playwright. La rama `feature/ui-modern-fluid` amplía el workflow para validar sus cambios; las mejoras incluyen transiciones accesibles, métricas de ocupación y estados de carga en borradores CR-03. Consulta [docs/PRUEBAS-FRONTEND.md](docs/PRUEBAS-FRONTEND.md) para la cobertura y los resultados más recientes.

## Documentación del proyecto

- [PROJECT_CONTEXT.md](PROJECT_CONTEXT.md): contexto, estado, cronología y reglas de continuidad.
- [DECISIONS.md](DECISIONS.md): decisiones aprobadas e historial.
- [CHANGELOG.md](CHANGELOG.md): registro de cambios del proyecto.
- [MANUAL_USUARIO.md](MANUAL_USUARIO.md): procedimientos de usuario disponibles.
- [docs/MATRIZ-TRAZABILIDAD.md](docs/MATRIZ-TRAZABILIDAD.md): presupuesto, requisitos, código, pruebas y documentación.
- [docs/PRUEBAS-FRONTEND.md](docs/PRUEBAS-FRONTEND.md): estrategia de pruebas frontend.
- [docs/MEJORAS-UI-MODERNA-FLUIDA.md](docs/MEJORAS-UI-MODERNA-FLUIDA.md): criterios y alcance de la actualización visual.
- [docs/api.md](docs/api.md): endpoints locales documentados.
- [docs/INF-01-IMPORTACION-CR03.md](docs/INF-01-IMPORTACION-CR03.md): especificación y comportamiento de importación CR-03.
- [docs/SYS-01-MODELO-DATOS.md](docs/SYS-01-MODELO-DATOS.md): modelo de datos y reglas de persistencia.
- [docs/SYS-02-ARQUITECTURA.md](docs/SYS-02-ARQUITECTURA.md): arquitectura local y criterios de aceptación.
- [docs/SYS-03-SEGURIDAD.md](docs/SYS-03-SEGURIDAD.md): autenticación y seguridad local.
- [docs/MAE-01-REGISTRO-FISICO.md](docs/MAE-01-REGISTRO-FISICO.md): inicialización del registro.
- [docs/MAE-02-CONSULTA-FOLIOS-POSICIONES.md](docs/MAE-02-CONSULTA-FOLIOS-POSICIONES.md): consulta del registro físico.
- [MODEL_ROL.md](MODEL_ROL.md) y [DOC_GUIDE.md](DOC_GUIDE.md): gobernanza y normas documentales.

## Contribución y control de cambios

- Trabajar en ramas específicas; no hacer commits directos a main.
- Usar mensajes Conventional Commits.
- No alterar reglas de negocio ni alcance sin aprobación expresa.
- Mantener dependencias y recursos de ejecución compatibles con el requisito offline.
- Una funcionalidad no se considera terminada solo porque compile: requiere pruebas aplicables y evidencia documentada.

## Estado de distribución

Todavía no se declara disponible una versión instalable/portable final. La integración de pywebview, PyInstaller, WebView2, rutas persistentes y ejecución offline debe validarse como parte de SYS-05.
