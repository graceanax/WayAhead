// Solo para el servidor local. Este módulo no se incluye en el ZIP de Amplify.
import { dashboard } from "./dashboard.js";

async function request(path, options) {
  const response = await fetch("/demo/" + path, options);
  if (!response.ok) throw new Error("No se pudo consultar la demo.");
  return response.json();
}

async function preview() {
  const inventory = await request("inventory");
  const alerts = await fetch("/preview/alerts").then(response => response.json());
  const ui = dashboard(request);
  document.body.classList.add("signed-in");
  document.querySelector("#private-workspace").hidden = false;
  const status = document.querySelector("#auth-status");
  document.querySelector("#messages").append(status);
  status.textContent = "Vista previa local · Inventario ficticio. No se guardan cambios.";
  document.querySelector("#sign-out").textContent = "Volver a la demo ↗";
  document.querySelector("#sign-out").onclick = () => location.assign("/");
  document.querySelector("#csv-section").hidden = false;
  document.querySelector("#csv-form").replaceChildren("La revisión e importación requieren una sesión privada.");
  ui.render(inventory, alerts);
  document.querySelector("#manage").hidden = true;
  ui.navigate("home", false);
}

preview().catch(() => {
  document.querySelector("#auth-status").textContent = "No se pudo abrir la vista previa local.";
});
