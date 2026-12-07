# Arquitectura general — Gestor de Cursos de Posgrado

**Actualizado:** 2026-12-07
**Estado:** arquitectura aprobada e infraestructura base integrada; distribución final offline pendiente de SYS-05.

## 1. Visión general

La aplicación se ejecuta localmente en Windows. La interfaz está construida con React y TypeScript, el backend con FastAPI y la persistencia con SQLite. pywebview proporciona la ventana nativa de escritorio. El objetivo de distribución es una carpeta portable o ejecutable empaquetado que funcione sin Internet.

## 2. Componentes

| Componente | Tecnología | Responsabilidad |
|---|---|---|
| Interfaz | React + TypeScript + Vite | Presentación, navegación y comunicación HTTP con la API. |
| API | FastAPI + Uvicorn | Validación de solicitudes, autenticación y coordinación de servicios. |
| Dominio | Servicios Python | Reglas de negocio y operaciones del sistema. |
| Persistencia | SQLAlchemy + SQLite | Datos locales y relaciones. |
| Escritorio | pywebview | Ventana Windows y ciclo de vida de la aplicación local. |
| Distribución | PyInstaller | Empaquetado previsto de componentes y recursos. |

## 3. Comunicación

El frontend se comunica con FastAPI mediante HTTP local. El servidor debe escuchar únicamente en 127.0.0.1. React no accede directamente a SQLite; FastAPI delega las operaciones a los servicios de dominio, que utilizan SQLAlchemy.

En desarrollo, Vite sirve la interfaz y utiliza el proxy local de API. En producción, FastAPI debe servir los recursos frontend compilados. La aplicación final no debe cargar recursos desde CDN ni depender de servicios externos.

## 4. Datos y funcionamiento offline

SQLite almacena los datos en una ubicación local persistente. Los recursos de solo lectura pueden formar parte del paquete; los datos escribibles y respaldos deben permanecer fuera de ubicaciones temporales de extracción. La estrategia final de rutas, WebView2 y distribución se valida en SYS-05.

## 5. Estado de implementación

- Integrados: backend FastAPI, frontend React/Vite, API local, autenticación local, consulta del registro físico y contenedor de escritorio.
- Pendiente: pruebas automatizadas de interacción frontend.
- Pendiente: empaquetado PyInstaller definitivo, comprobación de WebView2 offline, pruebas en equipo limpio y validación de carpeta portable.

## 6. Documentación técnica

El diseño y los criterios detallados se mantienen en [SYS-02 — Arquitectura de la aplicación](SYS-02-ARQUITECTURA.md). La trazabilidad de requisitos se encuentra en [TRACEABILIDAD-REQUERIMIENTOS.md](TRACEABILIDAD-REQUERIMIENTOS.md).
