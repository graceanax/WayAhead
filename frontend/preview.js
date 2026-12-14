// Recorrido sin cuenta. El simulador usa exclusivamente la API pública.
import { dashboard } from "./dashboard.js";
import { decodeCsv, parseInventoryCsv } from "./inventory-csv.js";

const status = document.querySelector("#auth-status");

async function preview() {
  const response = await fetch("/demo-example.json");
  if (!response.ok) throw new Error("Ejemplo no disponible");
  const { inventory, alerts } = await response.json();
  const ui = dashboard();
  document.body.classList.add("signed-in");
  document.querySelector("#private-workspace").hidden = false;
  document.querySelector("#messages").append(status);
  status.textContent = "Demo sin cuenta · Datos ficticios. Las simulaciones no modifican el inventario.";
  document.querySelector("#sign-out").textContent = "Simulador rápido ↗";
  document.querySelector("#sign-out").onclick = () => location.assign("/");
  document.querySelector("#csv-section").hidden = false;
  document.querySelector("#csv-section .subtle").textContent =
    "Prueba la plantilla con datos ficticios. La revisión ocurre en tu navegador. El archivo no se envía ni sustituye el ejemplo.";
  const csv = document.querySelector("#csv-file");
  const summary = document.querySelector("#csv-summary");
  csv.onchange = () => { summary.textContent = ""; };
  document.querySelector("#csv-form").onsubmit = async event => {
    event.preventDefault();
    const file = csv.files[0];
    if (!file) return;
    try {
      if (!file.name.toLowerCase().endsWith(".csv")) throw new Error("Elige un archivo CSV.");
      const sample = parseInventoryCsv(decodeCsv(await file.arrayBuffer()));
      summary.textContent = "Archivo validado en este navegador. Servidores: " + sample.servers.length +
        " · Aplicaciones: " + sample.systems.length + " · Componentes: " + sample.components.length +
        " · Dependencias: " + sample.dependencies.length + ".";
    } catch (error) {
      summary.textContent = error.message;
    }
  };
  ui.render(inventory, alerts);
  document.querySelector("#manage").hidden = true;
  document.querySelector("#freshness").textContent += " · Ejemplo calculado el " + alerts.as_of + ".";
  ui.navigate("home", false);
}

preview().catch(() => {
  status.textContent = "No se pudo abrir el ejemplo. Recarga la página o vuelve al simulador rápido.";
});
