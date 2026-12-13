import { dashboard } from "./dashboard.js";
import { InMemoryWebStorage, UserManager, WebStorageStateStore } from "oidc-client-ts";
import { decodeCsv, parseInventoryCsv } from "./inventory-csv.js";

const config = window.WAY_AHEAD_PRIVATE_CONFIG;
const status = document.querySelector("#auth-status");
const signInButton = document.querySelector("#sign-in");
const signOutButton = document.querySelector("#sign-out");
const workspace = document.querySelector("#private-workspace");
const inventoryBox = document.querySelector("#private-inventory");
const importButton = document.querySelector("#import-example");
const replaceButton = document.querySelector("#replace-example");
const deleteButton = document.querySelector("#delete-inventory");
const csvSection = document.querySelector("#csv-section");
const csvForm = document.querySelector("#csv-form");
const csvFile = document.querySelector("#csv-file");
const csvSummary = document.querySelector("#csv-summary");
const csvImportButton = document.querySelector("#csv-import");
let manager;
let user;
let inventoryRevision = 0;
let pendingCsvInventory = null;
let ui;
const login = document.querySelector("#login");

function showSignedOut(message) {
  user = null;
  workspace.hidden = true;
  document.body.classList.remove("signed-in");
  login.hidden = false;
  signInButton.hidden = false;
  signOutButton.hidden = true;
  inventoryBox.replaceChildren();
  inventoryRevision = 0;
  pendingCsvInventory = null;
  csvForm.reset();
  csvSummary.textContent = "";
  login.after(status);
  status.textContent = message;
}

async function privateRequest(path, options = {}) {
  if (!user || user.expired) {
    showSignedOut("La sesión terminó. Inicia sesión otra vez.");
    throw new Error("Sesión terminada");
  }
  const response = await fetch(config.privateApi + path, {
    ...options,
    cache: "no-store",
    headers: { ...(options.headers || {}), Authorization: `Bearer ${user.access_token}` },
  });
  if (response.status === 401) {
    await manager.removeUser();
    showSignedOut("La sesión terminó. Inicia sesión otra vez.");
    throw new Error("Sesión terminada");
  }
  if (!response.ok) {
    const error = await response.json().catch(() => null);
    throw new Error(error?.error?.message || "No se pudo completar la solicitud.");
  }
  return response.json();
}

async function loadInventory() {
  const {inventory, revision} = await privateRequest("/v1/inventory");
  const support = await privateRequest("/v1/alerts").catch(() => null);
  if (!user) return;
  inventoryRevision = revision;
  const empty = !inventory.components.length;
  importButton.hidden = !empty;
  replaceButton.hidden = empty || (inventory.servers.some(s => s.alias === "demo-tienda") &&
    inventory.components.some(c => c.name === "WP Mail SMTP" && c.version === "4.10.0"));
  deleteButton.hidden = empty;
  csvSection.hidden = false;
  pendingCsvInventory = null;
  csvImportButton.hidden = true;
  csvForm.reset();
  csvSummary.textContent = "";
  ui.render(inventory, support?.inventory_revision === revision ? support : null);
  ui.navigate("home", false);
}

signInButton.addEventListener("click", async () => {
  if (!manager) return;
  status.textContent = "Abriendo el inicio de sesión…";
  try {
    await manager.signinRedirect();
  } catch {
    status.textContent = "No se pudo abrir el inicio de sesión.";
  }
});

signOutButton.addEventListener("click", async () => {
  if (!manager) return;
  await manager.removeUser();
  showSignedOut("Cerrando sesión…");
  const url = new URL(config.cognitoDomain + "/logout");
  url.searchParams.set("client_id", config.clientId);
  url.searchParams.set("logout_uri", location.origin + "/");
  location.assign(url.href);
});

importButton.addEventListener("click", async () => {
  importButton.disabled = true;
  status.textContent = "Cargando el ejemplo de demostración…";
  try {
    const sampleResponse = await fetch(config.demoApi + "/demo/inventory", { cache: "no-store" });
    if (!sampleResponse.ok) throw new Error("Ejemplo no disponible");
    const sample = await sampleResponse.json();
    await privateRequest("/v1/inventory/import", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ expected_revision: 0, inventory: sample }),
    });
    await loadInventory();
    status.textContent = "Ejemplo de demostración cargado en tu espacio.";
  } catch {
    status.textContent = "No se pudo cargar el ejemplo. Recarga el espacio para revisar su estado.";
  } finally {
    importButton.disabled = false;
  }
});

replaceButton.addEventListener("click", async () => {
  if (!window.confirm("Esto sustituirá el inventario que tienes guardado por el ejemplo ficticio de Moodle y WordPress. ¿Continuar?")) return;
  replaceButton.disabled = true;
  status.textContent = "Cargando el ejemplo nuevo…";
  try {
    const sampleResponse = await fetch(config.demoApi + "/demo/inventory", { cache: "no-store" });
    if (!sampleResponse.ok) throw new Error("Ejemplo no disponible");
    const sample = await sampleResponse.json();
    await privateRequest("/v1/inventory/replace", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ expected_revision: inventoryRevision, inventory: sample }),
    });
    await loadInventory();
    status.textContent = "Ejemplo de dos servidores cargado. Tu cuenta sigue activa.";
  } catch (error) {
    status.textContent = error.message || "No se pudo cambiar el ejemplo; recarga para revisar el inventario.";
  } finally {
    replaceButton.disabled = false;
  }
});

csvFile.addEventListener("change", () => {
  pendingCsvInventory = null;
  csvImportButton.hidden = true;
  csvSummary.textContent = "";
});

csvForm.addEventListener("submit", async (event) => {
  event.preventDefault();
  pendingCsvInventory = null;
  csvImportButton.hidden = true;
  const file = csvFile.files?.[0];
  if (!file) return;
  try {
    if (!file.name.toLowerCase().endsWith(".csv")) throw new Error("Selecciona un archivo .csv.");
    const text = decodeCsv(await file.arrayBuffer());
    const inventory = parseInventoryCsv(text);
    pendingCsvInventory = inventory;
    csvSummary.textContent = `Revisión local: ${inventory.servers.length} servidor(es), ${inventory.systems.length} sistema(s), ${inventory.components.length} componente(s) y ${inventory.dependencies.length} dependencia(s).`;
    csvImportButton.textContent = inventoryRevision ? "Sustituir inventario por este CSV" : "Guardar inventario de prueba";
    csvImportButton.hidden = false;
  } catch (error) {
    csvSummary.textContent = error.message || "No se pudo leer el archivo CSV.";
  }
});

csvImportButton.addEventListener("click", async () => {
  const replace = inventoryRevision > 0;
  if (!pendingCsvInventory || !window.confirm(replace ?
    "Se sustituirá todo el inventario guardado por este CSV de prueba. ¿Continuar?" :
    "¿Guardar este inventario ficticio en tu espacio privado?")) return;
  csvImportButton.disabled = true;
  try {
    await privateRequest(replace ? "/v1/inventory/replace" : "/v1/inventory/import", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ expected_revision: inventoryRevision, inventory: pendingCsvInventory }),
    });
    pendingCsvInventory = null;
    csvForm.reset();
    await loadInventory();
    status.textContent = "CSV de prueba importado. El archivo original no se guardó.";
  } catch {
    csvSummary.textContent = "La API rechazó el inventario. Revisa IDs, relaciones, versiones y límites de la plantilla.";
  } finally {
    csvImportButton.disabled = false;
  }
});

deleteButton.addEventListener("click", async () => {
  if (!window.confirm("¿Eliminar el inventario de prueba? Esta acción no se puede deshacer.")) return;
  deleteButton.disabled = true;
  status.textContent = "Eliminando el inventario de prueba…";
  try {
    await privateRequest("/v1/inventory", {
      method: "DELETE",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ expected_revision: inventoryRevision }),
    });
    await loadInventory();
    status.textContent = "Inventario de prueba eliminado. Tu cuenta sigue activa.";
  } catch {
    status.textContent = "No se pudo eliminar el inventario. Recarga la página y vuelve a intentarlo.";
  } finally {
    deleteButton.disabled = false;
  }
});

async function start() {
  if (!config) {
    showSignedOut("El acceso privado está disponible en la página publicada.");
    signInButton.disabled = true;
    return;
  }
  manager = new UserManager({
    authority: config.authority,
    client_id: config.clientId,
    redirect_uri: location.origin + "/private.html",
    post_logout_redirect_uri: location.origin + "/",
    response_type: "code",
    scope: "openid",
    loadUserInfo: false,
    automaticSilentRenew: false,
    monitorSession: false,
    userStore: new WebStorageStateStore({ store: new InMemoryWebStorage() }),
    stateStore: new WebStorageStateStore({ store: window.sessionStorage }),
  });
  if (location.search.includes("code=") || location.search.includes("error=")) {
    const callbackUrl = location.href;
    history.replaceState(null, "", location.pathname);
    try {
      user = await manager.signinRedirectCallback(callbackUrl);
    } catch {
      showSignedOut("No se pudo completar el inicio de sesión. Inténtalo de nuevo.");
      return;
    }
  }
  if (!user || user.expired) {
    showSignedOut("Inicia sesión para ver tu espacio privado de prueba.");
    return;
  }
  signInButton.hidden = true;
  signOutButton.hidden = false;
  document.body.classList.add("signed-in");
  login.hidden = true;
  document.querySelector("#messages").append(status);
  ui = dashboard((path, options) => privateRequest("/v1/" + (path === "simulate" ? "simulations" : path), options));
  workspace.hidden = false;
  workspace.inert = true;
  manager.events.addAccessTokenExpired(() => showSignedOut("La sesión terminó. Inicia sesión otra vez."));
  status.textContent = "Sesión activa. Cargando tu inventario…";
  try {
    await loadInventory();
    if (user) status.textContent = "Sesión activa. Solo se muestran los datos de esta cuenta.";
  } catch {
    if (user) showSignedOut("No se pudo cargar el inventario. Vuelve a iniciar sesión.");
  } finally {
    workspace.inert = false;
  }
}

start();
