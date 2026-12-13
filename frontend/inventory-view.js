"use strict";

window.wayAheadComponentLocation = function wayAheadComponentLocation(data, component) {
  const server = data.servers.find((item) => item.id === component.server_id);
  const systems = data.systems.filter((item) => component.system_ids.includes(item.id));
  return `${server?.alias || "Servidor sin nombre"} / ${systems.map((item) => item.alias).join(", ") || "Sin aplicación"}`;
};

window.renderWayAheadInventory = function renderWayAheadInventory(box, data, selectedServerId, onSelect) {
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
      rows.append(row);
    }
    app.append(rows);
    grid.append(app);
  }
  box.append(grid);
};
