# Mejoras visuales: interfaz moderna y fluida

**Estado:** mejoras iterativas en desarrollo en `feature/ui-modern-fluid`; la primera iteración y el resumen visual del registro físico están implementados. Se está ampliando la revisión visual de estados de espera y accesibilidad.  
**Fecha:** 10 de diciembre de 2026.

## Objetivo

Mejorar la fluidez, claridad y respuesta visual de la interfaz existente sin cambiar las reglas de negocio, el alcance funcional ni la arquitectura offline aprobada.

## Principios de diseño

- Mantener la estructura de navegación actual y mejorar su respuesta visual antes de considerar cambios estructurales mayores.
- Priorizar animaciones de opacidad y transformación para evitar saltos de distribución.
- Mantener tiempos breves: microinteracciones alrededor de 160 ms, controles y superficies alrededor de 200 ms, y entrada de páginas alrededor de 260 ms.
- Respetar `prefers-reduced-motion` en todos los elementos animados.
- No añadir fuentes, iconos, bibliotecas, recursos remotos ni CDN.
- Mantener accesibilidad por teclado, estados de foco y semántica de controles.
- Conservar la consulta del registro físico en modo estrictamente de solo lectura.

## Primera iteración implementada

### Navegación y pantallas

- Indicador inferior animado para la sección activa.
- Barra de navegación adhesiva con sombra discreta.
- Entrada suave de las pantallas principales.
- Conservación de los nombres y destinos de navegación existentes.
- Accesos directos desde Inicio a Registro físico e Informes CR-03; el área de Certificados sigue sin presentar una acción hasta que se implemente su flujo.

### Superficies, controles y formularios

- Tokens CSS compartidos para duraciones, curva de movimiento y sombras.
- Elevación discreta de tarjetas y paneles al pasar el puntero.
- Respuesta de presión en botones y posiciones.
- Transiciones de borde y foco en campos y selectores.
- Entrada visual de mensajes de estado y paneles de detalle.

### Registro físico

- Resumen visual calculado desde los datos recibidos: libros, tomos, folios, posiciones totales y posiciones ocupadas.
- Indicador de ocupación del registro con porcentaje calculado, sin alterar ni persistir datos.
- Entrada escalonada de las posiciones del folio.
- Indicador de ocupación del folio seleccionado, con cantidad ocupada, total de posiciones y barra de progreso accesible.
- Realce de selección, estados ocupados/libres y microinteracciones al seleccionar.
- No se altera la jerarquía Libro → Tomo → Folio → 25 posiciones.
- No se añaden acciones de edición, eliminación o reasignación.

### Informes CR-03

- Zona de carga con selección convencional y arrastre de archivos DOCX.
- Realce visual mientras se arrastra un archivo sobre la zona.
- Se conserva el procesamiento local, la vista previa, las correcciones y el guardado como borrador.
- Estados visibles de carga al consultar y abrir borradores, con controles deshabilitados durante la operación para evitar solicitudes duplicadas.
- Fecha y hora de creación visibles en cada borrador, con formato local legible y alternativa segura cuando el dato no se puede interpretar.
- Acciones de apertura de borradores con nombres accesibles que identifican el informe y anuncian su estado mientras se abre.
- Anuncio accesible del archivo seleccionado y mejor distribución del encabezado del folio en móviles.
- No se modifica el analizador DOCX ni se asignan posiciones físicas durante la vista previa o el guardado de borradores.

### Accesibilidad y responsive

- Regla global para reducir animaciones cuando el sistema operativo solicita movimiento reducido.
- Ajustes de navegación, cabecera, cuadrícula de posiciones y formularios en pantallas estrechas.
- Enlace de salto al contenido principal para navegación por teclado.
- Foco de teclado reforzado en navegación, acciones, selectores, campos y posiciones.
- Objetivos táctiles de al menos 44 px en los controles principales.
- Estados de carga comunicados mediante `aria-busy` en el registro físico.
- Se conserva el respeto a `prefers-reduced-motion`.

## Validaciones

El workflow `Validación de pruebas frontend` se amplió para ejecutarse también en ramas `feature/ui-*`. La ejecución CI [48617356182](https://github.com/JoseVMacR4/Gestor-de-Cursos-de-Posgrado/actions/runs/48617356182) validó 29 pruebas Vitest, 5 recorridos E2E y compilación TypeScript/Vite, incluyendo la fecha de creación y la ocupación del folio. La iteración posterior mejora los nombres accesibles de las acciones de borrador y el anuncio del archivo seleccionado; su CI está pendiente tras corregir una prueba que dependía del texto visible del botón. El recorrido móvil de 360 px y el enlace de salto al contenido principal quedaron cubiertos en esa ejecución. El resumen visual del registro incorpora pruebas específicas de métricas derivadas. La interfaz de borradores incorpora cobertura de los estados de espera al consultar y abrir registros. La iteración responsive/accesible añade una prueba del enlace de salto al contenido principal y un recorrido E2E con viewport móvil de 360 px; ambos quedaron validados en CI.

## Límites explícitos

- No se incorporan módulos nuevos ni funcionalidades de certificados que todavía no estén implementadas.
- No se cambia la lógica de autenticación, persistencia, importación, registro físico ni asignación de posiciones.
- No se introducen dependencias de ejecución adicionales.
- Las animaciones deben permanecer discretas y no retrasar operaciones ni bloquear controles.
