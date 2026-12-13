const inventoryList = document.querySelector("#inventory");
const componentSelect = document.querySelector("#component");
const versionInput = document.querySelector("#version");
const phpVersion = document.querySelector("#php-version");
const versionSource = document.querySelector("#version-source");
const moodleVersion = document.querySelector("#moodle-version");
const moodleSource = document.querySelector("#moodle-version-source");
const smtpVersion = document.querySelector("#smtp-version");
const smtpSource = document.querySelector("#smtp-version-source");
const form = document.querySelector("#simulation-form");
const resultBox = document.querySelector("#result");
const planBox = document.querySelector("#plan-result");
const scenarioBox = document.querySelector("#scenario-editor");
const apiBase = window.WAY_AHEAD_DEMO_API_BASE || "";
let inventory;
let selectedServerId;
let scenarioEditor;

function setVersionMode() {
  const selected = inventory?.components.find((item) => item.id === componentSelect.value);
  const isPhp = selected?.product_key === "php";
  const isMoodle = selected?.product_key === "moodle";
  const isSmtp = selected?.name === "WP Mail SMTP" && selected?.component_type === "plugin";
  phpVersion.hidden = !isPhp;
  phpVersion.required = isPhp;
  versionSource.hidden = !isPhp;
  document.querySelector("#php-version-label").hidden = !isPhp;
  moodleVersion.hidden = !isMoodle;
  moodleVersion.required = isMoodle;
  moodleSource.hidden = !isMoodle;
  document.querySelector("#moodle-version-label").hidden = !isMoodle;
  smtpVersion.hidden = !isSmtp;
  smtpVersion.required = isSmtp;
  smtpSource.hidden = !isSmtp;
  document.querySelector("#smtp-version-label").hidden = !isSmtp;
  versionInput.hidden = isPhp || isMoodle || isSmtp;
  versionInput.required = !isPhp && !isMoodle && !isSmtp;
  document.querySelector("#manual-version-label").hidden = isPhp || isMoodle || isSmtp;
  form.querySelector("button").disabled = !componentSelect.options.length || (isPhp && phpVersion.disabled) || (isMoodle && moodleVersion.disabled) || (isSmtp && smtpVersion.disabled);
}

async function loadSmtpVersion() {
  try {
    const response = await fetch(`${apiBase}/demo/wp-mail-smtp-version`, { cache: "no-store" });
    if (!response.ok) throw new Error("Fuente no disponible");
    const release = await response.json();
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
    const response = await fetch(`${apiBase}/demo/moodle-versions`, { cache: "no-store" });
    if (!response.ok) throw new Error("Fuente no disponible");
    const catalog = await response.json();
    moodleVersion.replaceChildren();
    for (const release of catalog.releases) {
      const option = document.createElement("option");
      option.value = release.version;
      option.textContent = `Moodle ${release.version}${release.status === "legacy" ? " · sin soporte; paso temporal" :
        ["4.5", "5.3"].includes(release.branch) ? " · LTS" : ""}`;
      moodleVersion.append(option);
    }
    moodleVersion.value = catalog.releases.find((release) => release.branch === "4.5")?.version || catalog.releases[0]?.version || "";
    moodleVersion.disabled = !catalog.releases.length;
    const link = element("a", "", "Ver publicación de Moodle");
    link.href = catalog.source_url;
    link.target = "_blank";
    link.rel = "noopener noreferrer";
    moodleSource.replaceChildren(document.createTextNode(`Consultado el ${catalog.consulted_on}. Incluye versiones intermedias sin soporte para ensayar la ruta; una versión publicada puede no ser compatible. `), link);
  } catch {
    moodleVersion.disabled = true;
    moodleSource.textContent = "No se pudo consultar Moodle. Intenta recargar la página.";
  }
  setVersionMode();
}

async function loadVersions() {
  try {
    const response = await fetch(`${apiBase}/demo/versions`, { cache: "no-store" });
    if (!response.ok) throw new Error("Fuente no disponible");
    const catalog = await response.json();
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

function showInventory(data) {
  inventory = data;
  selectedServerId = data.servers[0]?.id;
  showSelectedServer();
  document.querySelector("#component-count").textContent = `${data.servers.length} servidores · ${data.systems.length} aplicaciones`;
}

function showSelectedServer() {
  if (!inventory) return;
  window.renderWayAheadInventory(inventoryList, inventory, selectedServerId, (serverId) => {
    selectedServerId = serverId;
    showSelectedServer();
  }, (component) => scenarioEditor?.add(component));
  componentSelect.replaceChildren();
  const demoChoices = inventory.components.filter((item) => item.server_id === selectedServerId &&
    (item.product_key === "moodle" || (item.product_key === "php" && item.server_id === "server-demo") || item.name === "WP Mail SMTP"));
  for (const component of demoChoices) {
    const option = document.createElement("option");
    option.value = component.id;
    const applications = inventory.systems.filter((item) => component.system_ids.includes(item.id)).map((item) => item.alias);
    option.textContent = `${component.name} ${component.version} · ${applications.join(", ")}`;
    componentSelect.append(option);
  }
  const initial = inventory.components.find((item) => item.server_id === selectedServerId &&
    (item.product_key === "moodle" || item.name === "WP Mail SMTP"));
  if (initial) componentSelect.value = initial.id;
  scenarioEditor = window.createWayAheadScenarioEditor(scenarioBox, inventory, componentSelect, phpVersion);
  document.querySelector("#plan-section").hidden = true;
  resultBox.className = "result empty";
  resultBox.textContent = "Selecciona un componente y ejecuta la simulación.";
  setVersionMode();
}

function showResult(data) {
  window.renderWayAheadImpact(resultBox, data, planBox);
  document.querySelector("#plan-section").hidden = false;
  document.querySelector("#impact-section").scrollIntoView({ behavior: "smooth", block: "start" });
}

async function loadInventory() {
  try {
    const response = await fetch(`${apiBase}/demo/inventory`, { cache: "no-store" });
    if (!response.ok) throw new Error("No se pudo cargar el ejemplo");
    showInventory(await response.json());
    await loadVersions();
    await loadMoodleVersions();
    await loadSmtpVersion();
  } catch {
    inventoryList.textContent = "No se pudo cargar el ejemplo. Intenta recargar la página.";
    form.querySelector("button").disabled = true;
  }
}

componentSelect.addEventListener("change", () => { setVersionMode(); scenarioEditor?.refresh(); });

form.addEventListener("submit", async (event) => {
  event.preventDefault();
  if (!inventory) return;
  const button = form.querySelector("button");
  button.disabled = true;
  resultBox.className = "result empty";
  resultBox.textContent = "Calculando impacto…";
  try {
    const response = await fetch(`${apiBase}/demo/simulate`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ component_id: componentSelect.value, target_version: !phpVersion.hidden ? phpVersion.value : !moodleVersion.hidden ? moodleVersion.value : !smtpVersion.hidden ? smtpVersion.value : versionInput.value.trim(), drafts: scenarioEditor?.changes() || [] }),
      cache: "no-store",
    });
    if (!response.ok) throw new Error("Revisa el componente y la versión indicada.");
    showResult(await response.json());
  } catch (error) {
    resultBox.className = "result unknown";
    resultBox.textContent = error.message;
  } finally {
    setVersionMode();
  }
});

loadInventory();
