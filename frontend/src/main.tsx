import React from "react";
import ReactDOM from "react-dom/client";
import App from "./App";
import "./styles.css";

// Busco el contenedor HTML donde se montará la aplicación.
const rootElement = document.getElementById("root");

if (!rootElement) {
  throw new Error("No se encontró el elemento raíz de la aplicación.");
}

// Inicio React y renderizo el componente principal dentro del contenedor.
ReactDOM.createRoot(rootElement).render(
  <React.StrictMode>
    <App />
  </React.StrictMode>,
);
