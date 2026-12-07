# SYS-02 — Arquitectura de la aplicación

**Estado:** Arquitectura aprobada; infraestructura parcialmente implementada. Aceptación integral de producción/escritorio/empaquetado pendiente de verificación.  
**Fase:** 1  
**Prioridad:** Alta  
**Dependencia:** SYS-01 — Modelo de datos  
**Objetivo:** Establecer la arquitectura que permitirá ejecutar el sistema como una aplicación de escritorio, completamente local y sin conexión a Internet.

---

## 1. Objetivo

Definir cómo se integrarán el frontend, el backend, la base de datos y la aplicación de escritorio.

La aplicación deberá funcionar de manera autónoma en el equipo donde se instale, sin depender de servidores externos ni de una conexión a Internet.

## 2. Tecnologías aprobadas

| Componente | Tecnología |
|---|---|
| Frontend | React + TypeScript |
| Herramienta de construcción frontend | Vite |
| Backend | Python + FastAPI |
| Servidor HTTP | Uvicorn |
| Base de datos | SQLite 3 |
| ORM | SQLAlchemy 2 |
| Aplicación de escritorio | pywebview |
| Empaquetado | PyInstaller |

No se introducirán tecnologías adicionales sin justificar su necesidad y solicitar aprobación.

## 3. Arquitectura general

La aplicación estará formada por cuatro componentes principales:

1. **Frontend:** interfaz gráfica con React y TypeScript.
2. **Backend:** API local desarrollada con FastAPI.
3. **Persistencia:** SQLite gestionada mediante SQLAlchemy.
4. **Escritorio:** pywebview, encargado de mostrar la interfaz y controlar el ciclo de vida de la aplicación.

### Flujo de comunicación

El frontend enviará solicitudes HTTP al backend mediante `fetch`.

El backend recibirá las solicitudes, validará los datos y delegará las operaciones a los servicios correspondientes.

Los servicios utilizarán SQLAlchemy para consultar o modificar la base de datos SQLite.

El frontend nunca accederá directamente a la base de datos.

## 4. Comunicación frontend-backend

- La comunicación se realizará mediante una API REST local.
- El servidor escuchará exclusivamente en `127.0.0.1`.
- El puerto se seleccionará dinámicamente para evitar conflictos con otros procesos.
- Se reservará el socket antes de iniciar Uvicorn y se entregará al servidor para evitar condiciones de carrera.
- FastAPI servirá los archivos compilados del frontend en producción.
- Frontend y API compartirán el mismo origen.
- No se habilitará CORS de forma abierta.

Las rutas de la API estarán organizadas bajo un prefijo común, por ejemplo `/api`.

## 5. Frontend

El frontend se desarrollará con React, TypeScript y Vite.

Responsabilidades:

- Presentar las pantallas y formularios.
- Gestionar la navegación entre vistas.
- Validar los datos en el ámbito de la interfaz.
- Comunicarse con el backend mediante solicitudes HTTP.
- Mostrar los resultados y errores devueltos por la API.

La navegación entre vistas deberá mantener una selección coherente y permitir recargar rutas internas en producción. La librería concreta de enrutamiento deberá confirmarse en el frontend real; no se da por instalada una dependencia que no figure en el manifiesto.

En producción, las rutas internas deberán funcionar correctamente incluso cuando se recargue una página.

Los recursos necesarios para la interfaz se incluirán en la aplicación. No se utilizarán CDN ni recursos externos que requieran Internet.

## 6. Backend

FastAPI será el punto de entrada para las operaciones del sistema.

Responsabilidades:

- Exponer los endpoints de la API.
- Validar las solicitudes.
- Gestionar errores y respuestas.
- Invocar los servicios de negocio.
- Gestionar las conexiones con la base de datos.
- Servir el frontend compilado durante la ejecución de producción.

Se mantendrá la separación entre API, servicios, modelos y configuración.

La lógica de negocio no deberá implementarse directamente dentro de los endpoints.

## 7. Base de datos

Se conservará la infraestructura de persistencia definida en SYS-01:

- SQLite 3 como motor de base de datos.
- SQLAlchemy 2 como ORM.
- Modelos y relaciones ya aprobados.
- Migraciones para gestionar la evolución del esquema.

La aplicación utilizará una ubicación persistente para la base de datos, independiente de los archivos temporales o de la carpeta de instalación.

La ubicación definitiva deberá contemplar las particularidades de ejecución y empaquetado de Windows.

## 8. Aplicación de escritorio

pywebview será el contenedor de la interfaz gráfica.

El proceso principal será responsable de:

1. Preparar la configuración de ejecución.
2. Iniciar el backend local.
3. Comprobar que el servidor está disponible.
4. Obtener la dirección local asignada.
5. Abrir la ventana de escritorio apuntando a esa dirección.
6. Mantener el backend activo mientras la ventana esté abierta.
7. Detener el servidor y liberar los recursos al cerrar la aplicación.

El cierre deberá contemplar la finalización del servidor y la liberación de las conexiones con SQLite.

## 9. Ciclo de vida de la aplicación

### Inicio

1. Se inicia el proceso principal.
2. Se prepara la configuración.
3. Se reserva un puerto local disponible.
4. Se inicia Uvicorn utilizando el socket reservado.
5. Se comprueba que FastAPI responde correctamente.
6. Se abre la ventana pywebview.
7. El usuario puede trabajar con el sistema.

### Cierre

1. Se detecta el cierre de la ventana.
2. Se solicita la parada ordenada de Uvicorn.
3. Se cierran las conexiones y sesiones de base de datos.
4. Se liberan los recursos del proceso.
5. Finaliza la aplicación.

Si el backend no consigue iniciar, no deberá abrirse una ventana que presente una aplicación aparentemente funcional pero que no pueda operar.

## 10. Entornos de ejecución

### Desarrollo

- Vite ejecutará el frontend en su servidor de desarrollo.
- FastAPI ejecutará el backend por separado.
- El frontend se conectará a la API local.
- Se permitirá la configuración de desarrollo necesaria sin habilitar CORS indiscriminadamente.

### Producción

- Vite generará los archivos estáticos del frontend.
- FastAPI servirá esos archivos.
- pywebview abrirá la dirección local del backend.
- PyInstaller empaquetará los componentes necesarios para distribuir la aplicación.

La ejecución de producción no dependerá de instalaciones externas de Node.js ni de herramientas de desarrollo.

## 11. Seguridad y funcionamiento offline

- El backend escuchará únicamente en la interfaz local.
- No se expondrá la API a otros equipos de la red.
- No se utilizarán servicios externos para el funcionamiento normal.
- No se cargarán bibliotecas desde CDN.
- Los datos permanecerán en el equipo local.

La autenticación, los roles y los permisos se definirán e implementarán dentro de SYS-03. SYS-02 dejará preparada la arquitectura para incorporarlos sin anticipar su implementación.

## 12. Estructura de directorios propuesta

```text
frontend/
    src/
    public/

backend/
    src/
        api/
        core/
        schemas/
        services/

desktop/

tests/
    backend/
    frontend/
    desktop/

docs/
    SYS-01-MODELO-DATOS.md
    SYS-02-ARQUITECTURA.md
```

La estructura definitiva respetará los archivos y directorios ya existentes en el repositorio. No se eliminarán ni moverán componentes de SYS-01 sin una justificación y aprobación específicas.

### Estado actual de la implementación

La tabla distingue los elementos ya respaldados por el repositorio de los que requieren una prueba de aceptación específica. No marcar SYS-02 como completamente aceptado hasta verificar el ciclo completo en un entorno Windows limpio.

| Criterio | Estado documental |
|---|---|
| FastAPI y ciclo de vida de recursos | Implementado en `backend/src/api/app.py`; inicializa SQLite/migraciones y limpia sesiones y motor al cerrar lifespan. |
| API loopback y puerto dinámico | Infraestructura existente; la verificación integral del arranque empaquetado queda pendiente. |
| Comunicación frontend/API | Parcialmente implementada; MAE-02 consume la API local. |
| Frontend compilado | Compilación TypeScript/Vite verificada en CI. |
| pywebview y ciclo completo de escritorio | Infraestructura presente; falta prueba de aceptación de inicio/cierre empaquetado. |
| Empaquetado PyInstaller y distribución portable | Pendiente de validar como producto distribuible. |
| Funcionamiento offline en equipo limpio | Requisito aprobado; falta evidencia de aceptación del paquete final. |
| Pruebas automatizadas frontend | Pendiente; ver `docs/PRUEBAS-FRONTEND.md`. |

## 13. Criterios de aceptación

SYS-02 se considerará aceptado integralmente cuando:

- [x] El backend FastAPI pueda iniciarse correctamente en el entorno de desarrollo verificado.
- [ ] El servidor escuche exclusivamente en `127.0.0.1`.
- [ ] Se gestione un puerto disponible sin condiciones de carrera.
- [x] El frontend React pueda comunicarse con la API en el flujo local de MAE-02.
- [ ] FastAPI sirva el frontend compilado en producción.
- [ ] La navegación interna funcione después de recargar una ruta.
- [ ] pywebview abra correctamente la aplicación.
- [ ] El cierre de la ventana detenga el backend ordenadamente.
- [ ] Las conexiones de base de datos se liberen correctamente.
- [ ] Los recursos necesarios estén disponibles sin conexión a Internet.
- [ ] Existan pruebas automatizadas para los componentes y su integración (pendiente de instrumentar y ejecutar).
- [ ] La documentación describa cómo desarrollar, ejecutar y empaquetar la aplicación.

## 14. Fuera del alcance de SYS-02

No se implementarán en este bloque:

- Sistema de autenticación y gestión de sesiones.
- Roles y permisos de usuarios.
- Pantallas funcionales de gestión.
- Operaciones de registro de informes.
- Asignaciones físicas.
- Reglas de negocio pertenecientes a otros requisitos.

Estos elementos se abordarán en sus respectivos requisitos.

---

**Resultado esperado:** una arquitectura que permita ejecutar el sistema como aplicación de escritorio, con frontend y backend integrados, persistencia local y funcionamiento completamente offline. La aprobación de la arquitectura y la existencia de infraestructura no sustituyen la aceptación del ejecutable final; esa evidencia queda pendiente de SYS-05 y pruebas de escritorio.
