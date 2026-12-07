# Frontend

El frontend utiliza React, TypeScript y Vite.

## Instalación

Desde esta carpeta, instalar las dependencias con:

```bash
npm ci
```

## Desarrollo y validación

```bash
npm run dev
npm test
npm run build
```

Las herramientas de pruebas (Vitest, Testing Library y jsdom) son dependencias de desarrollo. No forman parte de las dependencias de ejecución ni de la distribución de la aplicación.

El archivo `package-lock.json` fija las versiones resueltas para que las instalaciones y las validaciones de integración continua sean reproducibles.
