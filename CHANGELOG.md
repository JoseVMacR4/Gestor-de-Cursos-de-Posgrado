## [Unreleased] - 2026-12-18

### Changed — MAE-01 / MAE-02
- Registro físico: cada tomo presenta 200 lados físicos organizados en 100 folios numerados con anverso y vuelta.
- Numeración: el anverso conserva 1–25 y la vuelta muestra 26–50.
- Asignación: cada nuevo informe comienza en el siguiente lado físico; el remanente del último lado utilizado queda cerrado y no puede reutilizarse.
- Consulta: la interfaz distingue posiciones ocupadas, libres y no disponibles, e identifica por separado «Folio N» y «Folio N vuelta».
- Migración 0008: conserva las asignaciones e identificadores existentes y reconstruye el cierre de los remanentes históricos.

### Tests
- Se añaden pruebas backend para folio/vuelta, posiciones cerradas, asignación al siguiente lado y migración de datos existentes.
- Se amplían las pruebas frontend para la selección de vueltas, numeración 26–50 y estado no disponible.

# Changelog

## [Unreleased] - 2026-12-17

### Corregido — INF-01
- Curso académico: se admite un año de cuatro cifras o dos años consecutivos separados por guion.
- Créditos de profesores: se importan del CR-03, son editables y se conservan sin recalcularlos desde las horas.
- Fechas: la fecha de inicio no puede ser posterior al día actual ni a la fecha de terminación; la fecha de terminación debe ser anterior al día actual. Las reglas se validan en frontend, API y registro definitivo.
- Interfaz: los datos generales se ordenan en cinco filas funcionales, con el título a todo lo ancho y las fechas al final.
- Notificaciones: las incidencias ya mostradas en el resumen de validación se excluyen de las observaciones de importación para evitar mensajes duplicados.
- Registro: el nombre del Vice Director Docente es obligatorio.
- Validaciones: se actualizan las advertencias al corregir profesores y se filtran caracteres no numéricos en campos numéricos.
- Interfaz: título ampliado y eliminación de la etiqueta redundante «Pendiente» en su listado.


## [2026-12-17] — Correcciones de edición y registro en INF-01

- Los borradores pueden guardarse aunque falten profesores o campos obligatorios; el listado muestra cuántas correcciones faltan.
- Los créditos de cursistas y profesores se calculan automáticamente: un crédito por cada 30 horas completas; los campos son de solo lectura.
- El número de participantes se calcula contando las filas reales de cursistas.
- Se valida el curso académico con el formato AAAA-AAAA y dos años consecutivos.
- Los mensajes de validación traducen los nombres internos de los campos a etiquetas en español.
- Las notas solo admiten 3, 4 o 5.
- Se incorpora la acción Registrar, conectada con el servicio transaccional de asignación física al Libro vigente.
- Las tres acciones del editor tienen el mismo tamaño y distribución.
- Se amplían las pruebas de importación, guardado parcial, validación y registro físico.

## [2026-12-17] — Mejoras de navegación y edición exclusiva en INF-01

- La sección activa se conserva al refrescar y se sincroniza con el historial del navegador.
- La edición y consulta de un informe se muestran en una vista exclusiva, sin importador, listados ni navegación ajena al documento.
- Se reorganiza la distribución del panel de importación y se corrige el cursor de los botones deshabilitados.
- Se amplían las pruebas E2E para cubrir persistencia de sección y aislamiento de la edición.


Todos los cambios relevantes de este proyecto se documentan en este archivo siguiendo el formato Keep a Changelog. Las versiones y fechas corresponden a entregas identificadas; no se inventan versiones publicadas.

## [Unreleased]

### Changed
- Identidad de acceso: Facultad de Ciencias Médicas «Mariana Grajales Cuello» y Departamento de Investigación y Posgrado; nombre de la aplicación autenticada: Gestor de Actividades de Superación Profesional.
- Paleta visual institucional actualizada a azul `#0097E6` y morado `#291673`, con degradados entre ambos.
- Regla de impresión documentada: numeración física de 1 a 25 que se reinicia en cada folio; no se imprimen números 26 o superiores. La asignación y el correlativo interno permanecen intactos.

### Added
- Importación de informes CR-03 en formato heredado `.doc`, con conversión local a DOCX mediante LibreOffice Writer, además del formato `.docx` existente.
- Sistema visual compartido de animaciones, transiciones y microinteracciones.
- Resumen visual del registro físico con métricas calculadas de libros, tomos, folios y ocupación porcentual, sin modificar datos.
- Indicador de ocupación del folio seleccionado con cantidad, total y barra de progreso accesible; el recorrido E2E verifica su representación.
- Fecha y hora de creación visibles en el listado de borradores CR-03.
- Acciones de borrador con nombres accesibles que identifican el informe y anuncian la apertura en curso.
- Anuncio accesible del archivo seleccionado y ajuste del encabezado de folio para pantallas estrechas.
- Estados de carga visibles al consultar y abrir borradores CR-03, con bloqueo de acciones duplicadas.
- Enlace de salto al contenido principal, focos de teclado reforzados y ajustes responsive para navegación, cabecera y formularios.
- Validación en GitHub Actions: 29 pruebas Vitest, 5 recorridos E2E (incluido móvil a 360 px) y compilación aprobados en la ejecución `48617356182`; la última mejora de accesibilidad está pendiente de CI.
- Zona de arrastre y selección local de archivos DOCX en la importación CR-03.
- Importación local del informe oficial CR-03 en formato DOCX con vista previa editable.
- Guardado, listado, recuperación y actualización de borradores sin asignación física.
- Pruebas backend/frontend y recorrido E2E para el flujo de importación CR-03.
- Matriz de trazabilidad entre partidas del presupuesto, requerimientos, código, pruebas y documentación.
- Estrategia de pruebas frontend con niveles unitario, componentes, integración y E2E.

### Changed
- INF-01 se integró en `main` mediante el PR #20; la pantalla Inicio refleja ahora la disponibilidad de la importación CR-03.
- El workflow de pruebas frontend también valida las ramas `feature/ui-*`.
- La interfaz incorpora la sección Informes CR-03 y la revisión de profesores/cursistas; las 30 filas impresas en el modelo oficial no son un límite.
- Se mejora la claridad del porcentaje de ocupación del registro físico y de los estados de espera en la gestión de borradores.
- La documentación de API, manual de usuario, contexto, decisiones y trazabilidad refleja INF-01 en su rama de trabajo.
- Sincronización del README y del contexto del proyecto con el estado real de SYS-01, SYS-02, SYS-03, MAE-01 y MAE-02.
- Actualización de la especificación MAE-02 para reflejar su implementación e integración.
- Aclaración de que SYS-02 cuenta con infraestructura implementada, pero la aceptación integral del escritorio y empaquetado sigue pendiente.
- Actualización del manual de usuario y de la referencia de API.
- Registro de la decisión de sincronización documental.

### Fixed
- Referencias obsoletas que indicaban que MAE-02 seguía pendiente.
- Descripción imprecisa de las pruebas frontend: el build TypeScript/Vite no equivale a pruebas automatizadas de interacción.

### Removed
- No aplica.

### Security
- El análisis DOCX se realiza localmente; no se envían documentos a servicios externos.
- Las rutas de importación y borradores requieren autenticación local.
- La vista previa no persiste información ni crea asignaciones físicas.
- No se modificaron credenciales ni mecanismos existentes de hash de contraseñas.
- Se mantienen las reglas de autenticación local y protección de datos documentadas en SYS-03.
