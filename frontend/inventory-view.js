"use strict";

window.wayAheadComponentLocation = function wayAheadComponentLocation(data, component) {
  const server = data.servers.find((item) => item.id === component.server_id);
  const systems = data.systems.filter((item) => component.system_ids.includes(item.id));
  return `${server?.alias || "Servidor sin nombre"} / ${systems.map((item) => item.alias).join(", ") || "Sin aplicación"}`;
};

window.renderWayAheadInventory = function renderWayAheadInventory(box, data, selectedServerId, onSelect, onEdit) {
  box.replaceChildren();
  const types = { os: "Sistema operativo", platform: "Plataforma", database: "Base de datos",
                  runtime: "Entorno", theme: "Tema", plugin: "Plugin" };
  const servers = data.servers || [];
  if (!servers.length) return;
  const activeId = servers.some((server) => server.id === selectedServerId) ? selectedServerId : servers[0].id;
  const picker = document.createElement("div");
  picker.className = "server-picker";
  picker.setAttribute("role", "group");
  picker.setAttribute("aria-label", "Seleccionar servidor");
  for (const server of servers) {
    const apps = data.systems.filter((system) => system.server_id === server.id);
    const button = document.createElement("button");
    button.type = "button";
    button.className = `server-choice${server.id === activeId ? " active" : ""}`;
    button.setAttribute("aria-pressed", String(server.id === activeId));
    const name = document.createElement("strong");
    name.textContent = server.alias;
    const count = document.createElement("span");
    count.textContent = `${apps.length} ${apps.length === 1 ? "aplicación" : "aplicaciones"}`;
    const list = document.createElement("small");
    list.textContent = apps.map((app) => app.alias).join(" · ") || "Sin aplicaciones";
    button.append(name, count, list);
    button.addEventListener("click", () => onSelect(server.id));
    picker.append(button);
  }
  box.append(picker);
  const server = servers.find((item) => item.id === activeId);
  const heading = document.createElement("h3");
  heading.className = "selected-server-heading";
  heading.textContent = `Aplicaciones en ${server.alias}`;
  box.append(heading);
  const grid = document.createElement("div");
  grid.className = "applications-grid";
  for (const system of data.systems.filter((item) => item.server_id === activeId)) {
    const app = document.createElement("section");
    app.className = "application-card";
    const label = document.createElement("h4");
    label.textContent = system.alias;
    app.append(label);
    const components = data.components.filter((item) => item.server_id === activeId && item.system_ids.includes(system.id));
    const summary = document.createElement("p");
    summary.className = "application-count";
    summary.textContent = `${components.length} componentes`;
    app.append(summary);
    const rows = document.createElement("div");
    rows.className = "application-components";
    for (const component of components) {
      const row = document.createElement("div");
      row.className = "inventory-item";
      const detail = document.createElement("div");
      const name = document.createElement("strong");
      name.className = "item-name";
      name.textContent = component.name;
      const meta = document.createElement("div");
      meta.className = "item-meta";
      meta.textContent = `${types[component.component_type] || "Componente"} · ${component.version}`
        + (component.internal_version ? ` · interna ${component.internal_version}` : "");
      detail.append(name, meta);
      row.append(detail);
      if (onEdit) {
        const edit = document.createElement("button");
        edit.type = "button";
        edit.className = "component-edit";
        edit.textContent = "Probar versión";
        edit.setAttribute("aria-label", `Probar otra versión de ${component.name}`);
        edit.addEventListener("click", () => onEdit(component));
        row.append(edit);
      }
      rows.append(row);
    }
    app.append(rows);
    grid.append(app);
  }
  box.append(grid);
};

window.createWayAheadScenarioEditor = function createWayAheadScenarioEditor(box, inventory, primarySelect, phpSelect) {
  const drafts = new Map();
  const byId = new Map(inventory.components.map((item) => [item.id, item]));
  const getChanges = () => [...drafts].map(([componentId, control]) => {
    const item = byId.get(componentId);
    const version = control.value.trim();
    return { component_id: componentId, version,
      ...(item.name === "Botones" && version === "4.5" ? { internal_version: "2025110405" } : {}) };
  }).filter((draft) => draft.version && draft.version !== byId.get(draft.component_id).version);
  const refresh = () => {
    box.hidden = !drafts.size;
    for (const [id, control] of drafts) {
      if (id === primarySelect.value) {
        control.closest(".scenario-row")?.remove();
        drafts.delete(id);
      }
    }
    box.hidden = !drafts.size;
  };
  box.replaceChildren();
  box.append(Object.assign(document.createElement("h3"), { textContent: "Combina otros cambios" }),
    Object.assign(document.createElement("p"), { className: "subtle",
      textContent: "Estas versiones son solo para la prueba. La aplicación no modifica el inventario." }));
  const list = document.createElement("div");
  list.className = "scenario-list";
  box.append(list);
  box.hidden = true;
  return {
    add(item) {
      if (item.id === primarySelect.value) {
        primarySelect.scrollIntoView({ behavior: "smooth", block: "center" });
        return;
      }
      if (drafts.has(item.id)) {
        drafts.get(item.id).focus();
        return;
      }
      if (drafts.size >= 8) return;
      const row = document.createElement("div");
      row.className = "scenario-row";
      const label = document.createElement("label");
      label.textContent = `${item.name}: ${item.version} → versión para probar`;
      let control;
      if (item.product_key === "php" || item.name === "Botones") {
        control = document.createElement("select");
        const options = item.name === "Botones"
          ? [[item.version, `Mantener ${item.version}`], ["4.5", "Edición para Moodle 4.5 · 2025110405"]]
          : [[item.version, `Mantener ${item.version}`],
            ...[...phpSelect.options].filter((option) => option.value !== item.version)
              .map((option) => [option.value, option.textContent])];
        for (const [value, text] of options) {
          const option = document.createElement("option");
          option.value = value;
          option.textContent = text;
          control.append(option);
        }
      } else {
        control = document.createElement("input");
        control.type = "text";
        control.maxLength = 64;
        control.value = item.version;
        control.autocomplete = "off";
        control.spellcheck = false;
      }
      control.id = `draft-${item.id.replace(/[^a-zA-Z0-9_-]/g, "-")}`;
      label.htmlFor = control.id;
      const remove = document.createElement("button");
      remove.type = "button";
      remove.className = "secondary-button";
      remove.textContent = "Quitar";
      remove.addEventListener("click", () => { drafts.delete(item.id); row.remove(); refresh(); });
      row.append(label, control, remove);
      list.append(row);
      drafts.set(item.id, control);
      refresh();
      box.scrollIntoView({ behavior: "smooth", block: "nearest" });
      control.focus();
    },
    changes: getChanges,
    refresh,
  };
};
