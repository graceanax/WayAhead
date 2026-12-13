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
const form = document.querySelector("#private-form");
const componentSelect = document.querySelector("#private-component");
const versionInput = document.querySelector("#private-version");
const phpVersion = document.querySelector("#private-php-version");
const versionSource = document.querySelector("#private-version-source");
const moodleVersion = document.querySelector("#private-moodle-version");
const moodleSource = document.querySelector("#private-moodle-version-source");
const smtpVersion = document.querySelector("#private-smtp-version");
const smtpSource = document.querySelector("#private-smtp-version-source");
const resultBox = document.querySelector("#private-result");
const planBox = document.querySelector("#private-plan-result");
const scenarioBox = document.querySelector("#private-scenario-editor");
const alertsPanel = document.querySelector("#private-alerts-panel");
const alertsBox = document.querySelector("#private-alerts");
const researchPanel = document.querySelector("#research-panel");
const researchForm = document.querySelector("#research-form");
const researchSelect = document.querySelector("#research-component");
const researchTarget = document.querySelector("#research-target");
const researchUrl = document.querySelector("#research-url");
const researchText = document.querySelector("#research-text");
const researchResult = document.querySelector("#research-result");
const researchEmpty = document.querySelector("#research-empty");
let manager;
let user;
let inventoryRevision = 0;
let pendingCsvInventory = null;
let currentComponents = [];
let currentInventory = null;
let selectedServerId = null;
let currentAlertsData = null;
let scenarioEditor;

function setVersionMode() {
  const selected = currentComponents.find((item) => item.id === componentSelect.value);
  const isPhp = selected?.product_key === "php";
  const isMoodle = selected?.product_key === "moodle";
  const isSmtp = selected?.name === "WP Mail SMTP" && selected?.component_type === "plugin";
  phpVersion.hidden = !isPhp;
  phpVersion.required = isPhp;
  versionSource.hidden = !isPhp;
  document.querySelector("#private-php-version-label").hidden = !isPhp;
  moodleVersion.hidden = !isMoodle;
  moodleVersion.required = isMoodle;
  moodleSource.hidden = !isMoodle;
  document.querySelector("#private-moodle-version-label").hidden = !isMoodle;
  smtpVersion.hidden = !isSmtp;
  smtpVersion.required = isSmtp;
  smtpSource.hidden = !isSmtp;
  document.querySelector("#private-smtp-version-label").hidden = !isSmtp;
  versionInput.hidden = isPhp || isMoodle || isSmtp;
  versionInput.required = !isPhp && !isMoodle && !isSmtp;
  document.querySelector("#private-manual-version-label").hidden = isPhp || isMoodle || isSmtp;
  form.querySelector("button").disabled = !componentSelect.options.length || (isPhp && phpVersion.disabled) || (isMoodle && moodleVersion.disabled) || (isSmtp && smtpVersion.disabled);
}

async function loadSmtpVersion() {
  try {
    const release = await privateRequest("/v1/wp-mail-smtp-version");
    const option = document.createElement("option");
    option.value = release.version;
    option.textContent = `WP Mail SMTP ${release.version}`;
    smtpVersion.replaceChildren(option);
    smtpVersion.disabled = false;
    const link = element("a", "", "Ver ficha oficial");
    link.href = release.source_url;
    link.target = "_blank";
    link.rel = "noopener noreferrer";
    smtpSource.replaceChildren(document.createTextNode(`Consultado el ${release.consulted_on}. Se revisarán WordPress y PHP. `), link);
  } catch {
    smtpVersion.disabled = true;
    smtpSource.textContent = "No se pudo consultar WordPress.org. Intenta recargar la página.";
  }
  setVersionMode();
}

async function loadMoodleVersions() {
  try {
    const catalog = await privateRequest("/v1/moodle-versions");
    moodleVersion.replaceChildren();
    researchTarget.replaceChildren();
    for (const release of catalog.releases) {
      const option = document.createElement("option");
      option.value = release.version;
      option.textContent = `Moodle ${release.version}${release.status === "legacy" ? " · sin soporte; paso temporal" :
        ["4.5", "5.3"].includes(release.branch) ? " · LTS" : ""}`;
      moodleVersion.append(option);
      const researchOption = document.createElement("option");
      researchOption.value = release.version;
      researchOption.textContent = `Moodle ${release.version}`;
      researchTarget.append(researchOption);
    }
    moodleVersion.value = catalog.releases.find((release) => release.branch === "4.5")?.version || catalog.releases[0]?.version || "";
    researchTarget.value = moodleVersion.value;
    researchTarget.disabled = !catalog.releases.length;
    moodleVersion.disabled = !catalog.releases.length;
    const link = element("a", "", "Ver publicación de Moodle");
    link.href = catalog.source_url;
    link.target = "_blank";
    link.rel = "noopener noreferrer";
    moodleSource.replaceChildren(document.createTextNode(`Consultado el ${catalog.consulted_on}. Incluye versiones intermedias sin soporte para ensayar la ruta; una versión publicada puede no ser compatible. `), link);
  } catch {
    moodleVersion.disabled = true;
    researchTarget.disabled = true;
    moodleSource.textContent = "No se pudo consultar Moodle. Intenta recargar la página.";
  }
  setVersionMode();
}

async function loadVersions() {
  try {
    const catalog = await privateRequest("/v1/versions");
    phpVersion.replaceChildren();
    for (const release of catalog.releases) {
      const option = document.createElement("option");
      option.value = release.version;
      option.textContent = `PHP ${release.version} · publicada ${release.published_on}`;
      phpVersion.append(option);
    }
    phpVersion.disabled = !catalog.releases.length;
    const link = element("a", "", "Ver versiones en php.net");
    link.href = catalog.source_url;
    link.target = "_blank";
    link.rel = "noopener noreferrer";
    versionSource.replaceChildren(document.createTextNode(`Consultado el ${catalog.consulted_on}. Publicada no significa compatible. `), link);
  } catch {
    phpVersion.disabled = true;
    versionSource.textContent = "No se pudo consultar php.net. Intenta recargar la página.";
  }
  setVersionMode();
}

function element(tag, className, text) {
  const node = document.createElement(tag);
  node.className = className;
  node.textContent = text;
  return node;
}

function showSignedOut(message) {
  user = null;
  workspace.hidden = true;
  document.querySelector("#private-impact-section").hidden = true;
  document.querySelector("#private-plan-section").hidden = true;
  alertsPanel.hidden = true;
  researchPanel.hidden = true;
  signInButton.hidden = false;
  signOutButton.hidden = true;
  inventoryBox.replaceChildren();
  alertsBox.replaceChildren();
  deleteButton.hidden = true;
  replaceButton.hidden = true;
  inventoryRevision = 0;
  currentComponents = [];
  currentInventory = null;
  selectedServerId = null;
  currentAlertsData = null;
  scenarioEditor = null;
  scenarioBox.replaceChildren();
  scenarioBox.hidden = true;
  pendingCsvInventory = null;
  csvSection.hidden = true;
  csvImportButton.hidden = true;
  csvForm.reset();
  csvSummary.textContent = "";
  researchForm.reset();
  researchResult.textContent = "Selecciona un componente y pega su documentación.";
  resultBox.textContent = "Carga el ejemplo para empezar.";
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

function showInventory(data) {
  document.querySelector("#private-impact-section").hidden = true;
  document.querySelector("#private-plan-section").hidden = true;
  currentAlertsData = null;
  currentInventory = data.inventory;
  scenarioEditor = null;
  scenarioBox.replaceChildren();
  scenarioBox.hidden = true;
  selectedServerId = data.inventory.servers.some((item) => item.id === selectedServerId)
    ? selectedServerId : data.inventory.servers[0]?.id;
  inventoryRevision = data.revision;
  inventoryBox.replaceChildren();
  componentSelect.replaceChildren();
  researchSelect.replaceChildren();
  const components = data.inventory.components;
  currentComponents = components;
  for (const component of components.filter((item) => ["theme", "plugin", "other"].includes(item.component_type) ||
      (!item.component_type && ["Edumy", "Botones"].includes(item.name)))) {
    const option = document.createElement("option");
    option.value = component.id;
    option.textContent = `${component.name} ${component.version} · ${window.wayAheadComponentLocation(data.inventory, component)}`;
    researchSelect.append(option);
  }
  researchPanel.hidden = true;
  researchEmpty.hidden = Boolean(researchSelect.options.length);
  researchForm.hidden = !researchSelect.options.length;
  if (!components.length) {
    inventoryBox.append(element("p", "subtle", "Tu espacio está vacío. Puedes cargar el ejemplo de demostración para probarlo."));
    importButton.hidden = false;
    replaceButton.hidden = true;
    deleteButton.hidden = true;
    csvSection.hidden = false;
    form.querySelector("button").disabled = true;
    setVersionMode();
    return;
  }
  importButton.hidden = true;
  replaceButton.hidden = data.inventory.servers.some((item) => item.alias === "demo-tienda") &&
    components.some((item) => item.name === "WP Mail SMTP" && item.version === "4.10.0");
  deleteButton.hidden = false;
  csvSection.hidden = true;
  pendingCsvInventory = null;
  csvImportButton.hidden = true;
  form.querySelector("button").disabled = false;
  showSelectedServer();
  resultBox.textContent = "Elige un componente y ejecuta la simulación.";
}

function showSelectedServer() {
  if (!currentInventory) return;
  window.renderWayAheadInventory(inventoryBox, currentInventory, selectedServerId, (serverId) => {
    selectedServerId = serverId;
    showSelectedServer();
  }, (component) => scenarioEditor?.add(component));
  componentSelect.replaceChildren();
  const serverAlias = currentInventory.servers.find((item) => item.id === selectedServerId)?.alias;
  const exampleServer = ["demo-lms", "demo-tienda"].includes(serverAlias);
  const choices = currentComponents.filter((item) => item.server_id === selectedServerId &&
    (!exampleServer || item.product_key === "moodle" ||
      (item.product_key === "php" && serverAlias === "demo-lms") || item.name === "WP Mail SMTP"));
  for (const component of choices) {
    const option = document.createElement("option");
    option.value = component.id;
    const applications = currentInventory.systems.filter((item) => component.system_ids.includes(item.id)).map((item) => item.alias);
    option.textContent = `${component.name} ${component.version} · ${applications.join(", ")}`;
    componentSelect.append(option);
  }
  const initial = currentComponents.find((item) => item.server_id === selectedServerId &&
    (item.product_key === "moodle" || item.name === "WP Mail SMTP"));
  if (initial) componentSelect.value = initial.id;
  scenarioEditor = window.createWayAheadScenarioEditor(scenarioBox, currentInventory, componentSelect, phpVersion);
  document.querySelector("#private-impact-section").hidden = true;
  document.querySelector("#private-plan-section").hidden = true;
  resultBox.className = "result empty";
  setVersionMode();
  resultBox.textContent = "Elige un componente y ejecuta la simulación.";
}

function showSimulation(data) {
  const impactSection = document.querySelector("#private-impact-section");
  impactSection.hidden = false;
  window.renderWayAheadImpact(resultBox, data, planBox);
  document.querySelector("#private-plan-section").hidden = false;
  impactSection.scrollIntoView({ behavior: "smooth", block: "start" });
}

function showAlerts(data) {
  currentAlertsData = data;
  alertsBox.replaceChildren();
  alertsPanel.hidden = false;
  const catalogNotice = data.catalog.stale
    ? `La última consulta es del ${data.catalog.consulted_on}. Los datos pueden estar desactualizados.`
    : `Última consulta: ${data.catalog.consulted_on}.`;
  alertsBox.append(element("p", data.catalog.stale ? "notice" : "subtle", catalogNotice));
  if (!data.alerts.length) {
    alertsBox.append(element("p", "subtle", "Carga el ejemplo de demostración para ver los avisos de soporte."));
    return;
  }
  const selectedAlerts = data.alerts.filter((item) => item.server_id === selectedServerId);
  const urgentCount = selectedAlerts.filter((item) => ["ended", "near_end"].includes(item.status)).length;
  const summary = element("p", "alert-summary", `${urgentCount} avisos prioritarios · ${selectedAlerts.length - urgentCount} adicionales en este servidor`);
  alertsBox.append(summary);
  const renderAlert = (alert, tone) => {
    const card = element("article", `impact-card ${tone}`, "");
    card.append(element("h4", "", `${alert.component_name} ${alert.version}`),
                element("p", "", alert.reason));
    if (alert.security_until) card.append(element("p", "item-meta", `Soporte de seguridad hasta ${alert.security_until}`));
    for (const [url, label] of [[alert.source?.url, "Ver fuente ↗"],
                                [alert.source?.alternative_url, "Ver tema Boost ↗"]]) {
      if (url?.startsWith("https://")) {
        const link = element("a", "", label);
        link.href = url;
        link.target = "_blank";
        link.rel = "noopener noreferrer";
        card.append(link, document.createTextNode(" "));
      }
    }
    return card;
  };
  for (const server of currentInventory.servers.filter((item) => item.id === selectedServerId)) {
    const serverAlerts = data.alerts.filter((item) => item.server_id === server.id);
    if (!serverAlerts.length) continue;
    const group = element("section", "alert-server", "");
    group.append(element("h3", "", server.alias));
    const appNames = currentInventory.systems.filter((item) => item.server_id === server.id).map((item) => item.alias);
    group.append(element("p", "subtle", appNames.join(" · ")));
    const urgent = serverAlerts.filter((item) => ["ended", "near_end"].includes(item.status));
    const vendor = serverAlerts.filter((item) => item.status === "unknown" && item.source?.url);
    const other = serverAlerts.filter((item) => item.status === "unknown" && !item.source?.url);
    const supported = serverAlerts.filter((item) => item.status === "supported");
    if (urgent.length) {
      group.append(element("h4", "alert-heading", "Atención prioritaria"));
      for (const alert of urgent) group.append(renderAlert(alert, "danger"));
    }
    if (vendor.length) {
      group.append(element("h4", "alert-heading", "Confirmar con el proveedor"));
      for (const alert of vendor) group.append(renderAlert(alert, "warning"));
    }
    if (other.length) {
      const details = element("details", "alert-details", "");
      details.append(element("summary", "", `${other.length} componentes sin evaluación automática de soporte`));
      for (const alert of other) details.append(renderAlert(alert, "candidate"));
      group.append(details);
    }
    if (supported.length) {
      const details = element("details", "alert-details", "");
      details.append(element("summary", "", `${supported.length} componentes con soporte según el catálogo`));
      for (const alert of supported) details.append(renderAlert(alert, "candidate"));
      group.append(details);
    }
    alertsBox.append(group);
  }
  alertsBox.append(element("p", "subtle", `Evaluado el ${data.as_of}. Verifica la fuente antes de actuar.`));
}

async function loadAlerts() {
  const data = await privateRequest("/v1/alerts");
  showAlerts(data);
}

async function loadInventory() {
  const data = await privateRequest("/v1/inventory");
  showInventory(data);
  await loadVersions();
  await loadMoodleVersions();
  await loadSmtpVersion();
}

componentSelect.addEventListener("change", () => { setVersionMode(); scenarioEditor?.refresh(); });

researchForm.addEventListener("submit", async (event) => {
  event.preventDefault();
  const button = researchForm.querySelector("button");
  button.disabled = true;
  researchResult.className = "result empty";
  researchResult.textContent = "Analizando el fragmento…";
  try {
    if (!researchTarget.value) throw new Error("Primero carga las versiones de Moodle.");
    const result = await privateRequest("/v1/research", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        component_id: researchSelect.value, target_version: researchTarget.value,
        source_url: researchUrl.value.trim(), source_text: researchText.value.trim(),
      }),
    });
    researchResult.replaceChildren();
    researchResult.className = "result unknown";
    const titles = { compatible: "El texto indica compatibilidad", incompatible: "El texto indica incompatibilidad", insufficient: "El texto no basta para concluir" };
    researchResult.append(element("h3", "", titles[result.claim] || "Resultado de la investigación"));
    researchResult.append(element("p", "", result.explanation));
    if (result.evidence) researchResult.append(element("p", "", `Frase encontrada: “${result.evidence}”`));
    const link = element("a", "", "Abrir documento aportado");
    link.href = result.source_url;
    link.target = "_blank";
    link.rel = "noopener noreferrer";
    researchResult.append(link, element("p", "plan-caution", "La fuente fue aportada por el usuario y no se verificó automáticamente. Confirma el documento antes de tomar una decisión."));
  } catch (error) {
    researchResult.className = "result unknown";
    researchResult.textContent = error.message || "No se pudo completar la investigación.";
  } finally {
    button.disabled = false;
  }
});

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
    csvImportButton.hidden = false;
  } catch (error) {
    csvSummary.textContent = error.message || "No se pudo leer el archivo CSV.";
  }
});

csvImportButton.addEventListener("click", async () => {
  if (!pendingCsvInventory || !window.confirm("¿Guardar este inventario ficticio en tu espacio privado?")) return;
  csvImportButton.disabled = true;
  try {
    await privateRequest("/v1/inventory/import", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ expected_revision: 0, inventory: pendingCsvInventory }),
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

form.addEventListener("submit", async (event) => {
  event.preventDefault();
  const button = form.querySelector("button");
  button.disabled = true;
  document.querySelector("#private-impact-section").hidden = false;
  resultBox.className = "result empty";
  resultBox.textContent = "Calculando impacto…";
  try {
    const data = await privateRequest("/v1/simulations", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ component_id: componentSelect.value, target_version: !phpVersion.hidden ? phpVersion.value : !moodleVersion.hidden ? moodleVersion.value : !smtpVersion.hidden ? smtpVersion.value : versionInput.value.trim(), drafts: scenarioEditor?.changes() || [] }),
    });
    showSimulation(data);
  } catch {
    resultBox.className = "result unknown";
    resultBox.textContent = "No se pudo completar la simulación. Revisa la versión o vuelve a iniciar sesión.";
  } finally {
    setVersionMode();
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
  workspace.hidden = false;
  status.textContent = "Sesión activa. Cargando tu inventario…";
  try {
    await loadInventory();
    status.textContent = "Sesión activa. Solo se muestran los datos de esta cuenta.";
  } catch {
    status.textContent = "No se pudo cargar el inventario. Inténtalo de nuevo más tarde.";
  }
}

start();
