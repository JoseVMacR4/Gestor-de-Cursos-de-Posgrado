# SYS-03 — Seguridad y Login Local

## 1. Objetivo y alcance
SYS-03 protege el acceso a la aplicación local y a las operaciones de la API mediante una única cuenta administradora. La autenticación funciona offline. Este documento describe la implementación en `feature/sys-03-security`, validada en CI e integrada en `main` mediante el PR #5.

## 2. Decisiones aprobadas
- Una sola cuenta administradora local, creada en el primer inicio; no hay usuarios adicionales, roles, cuenta técnica oculta, contraseña maestra ni puerta trasera.
- Login obligatorio y contraseña mínima de 8 caracteres.
- Cambio de contraseña desde Configuración, verificando la contraseña actual.
- Recuperación offline mediante código aleatorio de 32 bytes, mostrado una sola vez, almacenado como hash y rotado después de utilizarlo.
- Cinco fallos consecutivos activan bloqueo temporal de 60 segundos, nunca permanente.
- Sesiones en memoria del proceso, eliminadas al cerrar la aplicación.
- Auditoría de eventos relevantes sin guardar credenciales, tokens o códigos en texto plano.

## 3. Cuenta y credenciales
El modelo `User` incluye `recovery_code_hash`. Contraseñas y códigos se hashean con Argon2id mediante `argon2-cffi`. El código se genera con `secrets.token_urlsafe(32)`; el valor original solo se devuelve al usuario una vez. La migración v4 añade el hash; v5 refuerza la cuenta única.

Si se pierden contraseña y código, no existe acceso alternativo. El procedimiento de mantenimiento local para ese caso está pendiente de definición y documentación; no hay que asumir que existe una herramienta de restablecimiento implementada.

## 4. Configuración, login y logout
- `GET /api/auth/status`: informa si hace falta configuración inicial y si hay sesión autenticada; incluye username cuando corresponde.
- `POST /api/auth/setup`: crea la cuenta inicial, devuelve el código una sola vez, inicia sesión y establece cookie.
- `POST /api/auth/login`: verifica Argon2id, crea sesión, actualiza `last_login_at` y audita éxitos/fallos. Los errores de credenciales son genéricos.
- `POST /api/auth/logout`: revoca sesión, elimina cookie y registra logout cuando identifica al usuario; es idempotente.

El frontend muestra el código de recuperación y exige confirmar que se guardó antes de continuar.

## 5. Cambio y recuperación
`POST /api/auth/change-password` exige sesión, verifica contraseña actual, valida la nueva, rechaza reutilizar la misma contraseña, actualiza el hash y conserva el código de recuperación. Registra `password_changed`.

`POST /api/auth/recover` verifica el código, actualiza contraseña, invalida el código anterior, genera uno nuevo, revoca todas las sesiones y devuelve el nuevo código una sola vez. Login y recuperación tienen limitadores independientes. Los errores de autenticación/código son genéricos; contraseña inválida produce 422; bloqueo temporal produce 429 y `Retry-After`.

## 6. Sesiones y ciclo de vida
`SessionStore` genera tokens con `secrets.token_urlsafe(32)`, conserva su hash SHA-256 y sincroniza acceso mediante `threading.Lock`. Permite crear, consultar, revocar y limpiar sesiones.

La cookie `gestor_session` usa `HttpOnly`, `SameSite=Strict`, `Path=/` y `Secure=False` porque el servicio usa HTTP sobre loopback. El frontend no almacena token ni contraseña en storage. FastAPI crea el almacén durante lifespan y lo limpia en `finally`, incluso al cerrar por excepción.

`get_current_user` resuelve el usuario asociado a la cookie y sesión; `require_authenticated_user` devuelve HTTP 401 si no existe sesión válida o el usuario está inactivo.

## 7. Protección local y limitación de intentos
`LocalRequestGuard` comprueba que el servidor escucha en `127.0.0.1`, exige un único Host con host loopback y puerto esperado, y valida Origin cuando se envía: debe ser exactamente el origen HTTP loopback esperado. La ausencia de Origin está permitida.

El limitador aplica cinco fallos consecutivos y bloqueo temporal de 60 segundos. Los bloqueos responden 429 con `Retry-After`; no son permanentes. Login y recuperación utilizan limitadores separados.

## 8. Auditoría y migraciones
`AuditLog` guarda id, user_id nullable, event_type, username y occurred_at; no almacena contraseñas, tokens ni códigos. Eventos: `login_succeeded`, `login_failed`, `logout`, `recovery_failed`, `password_recovered`, `password_changed`.

- v4: `recovery_code_hash`.
- v5: enforcement de usuario único.
- v6: tabla `audit_log`. La creación inicial del esquema incluye el modelo y la migración asegura actualización de bases previas.

## 9. Contratos de API
| Método | Ruta | Función |
|---|---|---|
| GET | `/api/auth/status` | Estado de configuración y autenticación. |
| POST | `/api/auth/setup` | Crea cuenta inicial, código de recuperación y sesión. |
| POST | `/api/auth/login` | Verifica credenciales y crea sesión. |
| POST | `/api/auth/logout` | Revoca sesión y elimina cookie. |
| POST | `/api/auth/recover` | Recupera acceso, rota código y revoca sesiones. |
| POST | `/api/auth/change-password` | Cambia contraseña de usuario autenticado. |

## 10. Interfaz y validación
El frontend implementa setup, login, presentación única del código y confirmación, recuperación con nuevo código, cambio de contraseña en Configuración y logout con mensaje de error si el servidor no confirma el cierre.

GitHub Actions `47416474742` para el commit `f8a835fe1a743b8979b1387a78d40e234ef7433a`: SUCCESS; backend 104 pruebas aprobadas y 3 warnings; frontend `npm run build` correcto. No hay runner ni pruebas automatizadas de interacción frontend; compilar no equivale a probar esas interacciones.

## 11. Limitaciones y pendientes
- No hay multiusuario, roles ni autenticación remota.
- No hay contraseña maestra ni puerta trasera.
- La recuperación requiere el código de un solo uso.
- Falta definir/documentar el procedimiento de mantenimiento si se pierden ambas credenciales.
- No hay pruebas automatizadas de interacción frontend.
- SYS-03 está integrado en `main` mediante el PR #5 (merge commit `8cd4baa9f50a1092326a6517a47d6cddfa63d5ca`).
