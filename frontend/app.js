"use strict";

window.createSimulator = function createSimulator(apiRequest) {
  const form = document.querySelector("#simulation-form");
  const server = document.querySelector("#server");
  const apps = document.querySelector("#apps");
  const components = document.querySelector("#components");
  const os = document.querySelector("#os");
  const statusLine = document.querySelector("#status");
  const analysis = document.querySelector("#analysis");
  const submit = form.querySelector("[type=submit]");
  const reset = form.querySelector("[type=reset]");
  const apiBase = window.WAY_AHEAD_DEMO_API_BASE || "";
  const catalogs = new Map();
  const fields = new Map();
  let inventory;
  let activeApp;
  let busy = false;

  function node(tag, text, className) {
    const item = document.createElement(tag);
    if (text) item.textContent = text;
    if (className) item.className = className;
    return item;
  }

  let nextRequest = 0;
  async function request(path, options = {}) {
    if (apiRequest) return apiRequest(path, options);
    // La API pública admite una solicitud por segundo y ráfagas de tres.
    // Solo reintentamos lecturas y simulaciones sin persistencia.
    const wait = ms => new Promise(resolve => setTimeout(resolve, ms));
    let response;
    for (const delay of [0, 2200, 3400]) {
      if (delay && path === "simulate") submit.textContent = "Reintentando…";
      const start = Math.max(nextRequest, Date.now() + delay);
      nextRequest = start + (path === "simulate" ? 2100 : 600);
      await wait(Math.max(0, start - Date.now()));
      try {
        response = await fetch(apiBase + "/demo/" + path, options);
        if (response.status !== 429) break;
      } catch (error) {
        // Chrome puede ocultar el 429 si se limitó la solicitud OPTIONS.
        if (!(error instanceof TypeError) || delay === 3400) throw new Error("No se pudo conectar con la demo. Inténtalo de nuevo.");
      }
    }
    if (response.status === 429) throw new Error("Espera unos segundos y vuelve a intentarlo.");
    if (!response.ok) throw new Error(response.status === 422 ?
      "Revisa las versiones propuestas y vuelve a probar." : "No se pudo consultar la fuente. Vuelve a intentarlo.");
    return response.json();
  }

  function catalogKey(item) {
    if (item.component_type === "plugin" && ["WooCommerce", "Wordfence", "Elementor", "WP Mail SMTP"].includes(item.name)) {
      return item.name;
    }
    return item.product_key === "wordpress" ? "WordPress" : item.product_key;
  }

  function fillOptions({ item, select }) {
    const key = catalogKey(item);
    const wp = ["WordPress", "WooCommerce", "Wordfence", "Elementor", "WP Mail SMTP"].includes(key);
    const catalog = catalogs.get(wp ? "wordpress" : key);
    const value = select.value || item.version;
    select.replaceChildren(new Option(item.version, item.version));
    const add = (version, label = version) => {
      if (version !== item.version) select.add(new Option(label, version));
    };
    if (wp) {
      const latest = catalog?.releases.find(entry => entry.name === key);
      const name = select.closest(".version-row").querySelector(".component-name");
      name.querySelector(".wp-meta")?.remove();
      const info = node(latest ? "a" : "small", "", "wp-meta");
      if (latest) {
        const same = latest.version === item.version;
        const newer = latest.version.localeCompare(item.version, "en", { numeric: true }) > 0;
        info.textContent = same ? "Al día ↗" : "Última: " + latest.version + " ↗";
        info.classList.toggle("available", newer);
        info.href = latest.source_url;
        info.target = "_blank";
        info.rel = "noopener noreferrer";
        info.title = "WordPress.org · " + latest.consulted_on + " · PHP " + latest.requires_php + "+" +
          (latest.tested ? " · Probado hasta WordPress " + latest.tested : "");
        if (same) select.options[0].text = item.version + " · Última";
        else if (newer || key !== "WP Mail SMTP") add(latest.version, latest.version + " · Última");
      } else {
        info.textContent = catalog === undefined ? "Consultando…" : "Sin datos oficiales";
      }
      name.append(info);
      if (key !== "WP Mail SMTP") add("custom", "Otra versión…");
      select.disabled = select.options.length === 1;
    } else if (["php", "moodle"].includes(key)) {
      for (const release of catalog?.releases || []) {
        add(release.version, release.version + (release.status === "legacy" ? " · sin soporte" : ""));
      }
      select.disabled = !catalog?.releases.length;
      const release = catalog?.releases?.[0];
      const source = catalog?.source_url || release?.source_url;
      if (source?.startsWith("https:") && !select.closest(".version-row").querySelector("a")) {
        const link = node("a", " ↗");
        link.href = source;
        link.target = "_blank";
        link.rel = "noopener noreferrer";
        link.title = "Ver versiones oficiales de " + item.name;
        link.setAttribute("aria-label", link.title);
        select.closest(".version-row").querySelector("label").after(link);
      }
      if (select.disabled) select.options[0].text = catalog === null ? "Sin catálogo" : "Consultando…";
    } else if (item.name === "Botones") {
      add("4.5", "4.5 · edición 2025110405");
    } else {
      const examples = { Ubuntu: ["22.04.5 LTS", "24.04 LTS", "26.04 LTS"], MariaDB: ["10.6.22", "10.11.15", "11.4.0"] };
      for (const version of examples[item.name] || []) add(version);
      add("custom", "Otra versión…");
    }
    select.value = value;
  }

  function versionRow(item) {
    const row = node("div", "", "version-grid version-row");
    const title = node("label", item.name);
    const select = node("select");
    select.id = "version-" + item.id;
    title.htmlFor = select.id;
    select.setAttribute("aria-label", "Versión propuesta de " + item.name);
    const installed = node("span", item.version, "installed");
    installed.setAttribute("aria-label", "Versión instalada " + item.version);
    installed.id = "installed-" + item.id;
    select.setAttribute("aria-describedby", installed.id);
    const custom = node("input");
    custom.hidden = custom.disabled = true;
    custom.maxLength = 64;
    custom.placeholder = "Nueva versión";
    custom.setAttribute("aria-label", "Otra versión de " + item.name);
    if (item.product_key) {
      custom.pattern = "[0-9]+[.][0-9]+([.][0-9]+)?";
      custom.title = "Usa una versión numérica, por ejemplo 10.11.15";
    }
    const controls = node("div", "", "version-controls");
    controls.append(select, custom);
    const name = node("div", "", "component-name");
    name.append(title);
    row.append(name, installed, controls);
    const field = { item, row, select, custom };
    fields.set(item.id, field);
    fillOptions(field);
    select.addEventListener("change", () => {
      const manual = select.value === "custom";
      custom.hidden = custom.disabled = !manual;
      custom.required = manual;
      if (manual) custom.focus();
      update();
    });
    return row;
  }

  function changes() {
    const selected = [];
    for (const { item, select, custom, row } of fields.values()) {
      const version = select.value === "custom" ? custom.value.trim() : select.value;
      custom.setCustomValidity(!custom.disabled && !version ? "Escribe una versión." : "");
      const changed = version && version !== item.version;
      row.classList.toggle("changed", Boolean(changed));
      if (changed) selected.push({ item, version });
    }
    return selected;
  }

  function update() {
    analysis.hidden = true;
    const count = changes().length;
    reset.disabled = ![...fields.values()].some(f => f.select.value !== f.item.version);
    submit.disabled = busy || !count;
    const missing = [...fields.values()].some(f => f.select.disabled && catalogs.get(catalogKey(f.item)) === null);
    statusLine.textContent = (count ? count + (count === 1 ? " cambio seleccionado." : " cambios seleccionados.") :
      "Cambia una o varias versiones para probar.") + (missing ? " Falta un catálogo. Recarga para volver a consultar." : "");
  }

  function selectApp(app) {
    activeApp = app;
    for (const button of apps.children) button.setAttribute("aria-pressed", String(button.value === app?.id));
    for (const [id, field] of fields) if (field.item.component_type !== "os") fields.delete(id);
    components.replaceChildren();
    const items = inventory.components.filter(item => item.server_id === server.value &&
      item.component_type !== "os" && item.system_ids.includes(app?.id));
    document.querySelector("#context").textContent = app ? app.alias + " · " + items.length + (items.length === 1 ? " componente" : " componentes") : "Sin aplicaciones";
    for (const item of items) components.append(versionRow(item));
    update();
  }

  function selectServer() {
    fields.clear();
    os.replaceChildren();
    apps.replaceChildren();
    const systems = inventory.systems.filter(item => item.server_id === server.value);
    for (const item of inventory.components.filter(c => c.server_id === server.value && c.component_type === "os")) {
      os.append(node("p", "Sistema operativo · " + item.name, "os-name"), versionRow(item));
      os.append(node("small", "El cambio se evaluará para todas las aplicaciones del servidor."));
    }
    for (const system of systems) {
      const button = node("button", system.alias, "app-choice");
      button.type = "button";
      button.value = system.id;
      button.prepend(document.querySelector("#server-icon").content.cloneNode(true));
      button.addEventListener("click", () => {
        if (system !== activeApp) selectApp(system);
      });
      apps.append(button);
    }
    selectApp(systems[0]);
  }

  function setInventory(data) {
    inventory = data;
    analysis.hidden = true;
    server.replaceChildren(...data.servers.map(item => new Option(item.alias, item.id)));
    server.disabled = !data.servers.length;
    selectServer();
  }

  async function load() {
    try {
      setInventory(await request("inventory"));
    } catch {
      statusLine.textContent = "No se pudo cargar el inventario. Recarga la página.";
      return;
    }
    await loadCatalogs();
  }

  async function loadCatalogs() {
    for (const [key, path] of [["moodle", "moodle-versions"], ["php", "versions"], ["wordpress", "wordpress-versions"]]) {
      try {
        const data = await request(path);
        catalogs.set(key, data);
      } catch {
        catalogs.set(key, null);
      }
      for (const field of fields.values()) {
        if (key === "wordpress") {
          if (field.row.querySelector(".wp-meta")) fillOptions(field);
          continue;
        }
        if (catalogKey(field.item) !== key) continue;
        fillOptions(field);
        if (!catalogs.get(key)) statusLine.textContent = "Catálogo de " + field.item.name + " no disponible. Recarga para reintentar.";
      }
    }
  }

  server.addEventListener("change", selectServer);
  form.addEventListener("input", event => {
    if (event.target.tagName === "INPUT") update();
  });
  form.addEventListener("reset", event => {
    event.preventDefault();
    for (const { select, custom, item } of fields.values()) {
      select.value = item.version;
      custom.value = "";
      custom.hidden = custom.disabled = true;
      custom.required = false;
    }
    update();
  });

  function reveal(heading) {
    document.querySelector(heading).focus({ preventScroll: true });
    document.querySelector(heading).closest("section").scrollIntoView({ block: "start" });
  }

  document.querySelector("#back-to-setup").onclick = () => {
    server.focus({ preventScroll: true });
    if (apiRequest) form.scrollIntoView({ block: "start" });
    else if (window.innerWidth > 850) document.querySelector("main").scrollTop = 0;
    else form.scrollIntoView({ block: "start" });
  };
  document.querySelector("#jump-to-ai").onclick = () => reveal("#research-title");
  document.querySelector("#jump-to-plan").onclick = () => reveal("#plan-title");

  form.addEventListener("submit", async event => {
    event.preventDefault();
    // El motor aplica los cambios adicionales sobre una copia antes de evaluar el principal.
    const priority = item => ({ moodle: 1, WordPress: 1, "WP Mail SMTP": 2, php: 3, mariadb: 5 })[catalogKey(item)] || 6;
    const [primary, ...others] = changes().sort((a, b) => priority(a.item) - priority(b.item));
    if (!primary || busy) return;
    const drafts = others.map(({ item, version }) => ({
      component_id: item.id, version, ...(item.name === "Botones" ? { internal_version: "2025110405" } : {})
    }));
    if (others.length > 8) {
      statusLine.textContent = "Puedes probar hasta nueve cambios a la vez.";
      return;
    }
    const snapshot = inventory;
    busy = true;
    form.inert = true;
    submit.textContent = "Calculando…";
    try {
      const result = await request("simulate", {
        method: "POST", headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ component_id: primary.item.id, target_version: primary.version, drafts })
      });
      if (snapshot !== inventory) return;
      window.renderWayAheadImpact(document.querySelector("#result"), result, document.querySelector("#plan-result"), inventory);
      document.querySelector("#jump-to-ai").hidden = !result.action_report?.ai_research;
      analysis.hidden = false;
      reveal("#impact-title");
    } catch (error) {
      analysis.hidden = true;
      statusLine.textContent = error.message;
    } finally {
      form.inert = false;
      busy = false;
      submit.textContent = "Probar →";
    }
  });

  return { load, setInventory, loadCatalogs };
};

if (!document.body.classList.contains("private-app")) window.createSimulator().load();
