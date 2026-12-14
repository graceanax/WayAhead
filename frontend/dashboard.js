function element(tag, className, text) {
  const node = document.createElement(tag);
  node.className = className;
  node.textContent = text;
  return node;
}

const urgent = item => ["ended", "near_end"].includes(item.status);

export function dashboard(request) {
  const simulator = window.createSimulator(request);
  const pages = [...document.querySelectorAll("[data-page]")];
  const title = document.querySelector("#view-title");
  const summary = document.querySelector("#headline");
  const metrics = document.querySelector("#metrics");
  const list = document.querySelector("#server-list");
  const alertsBox = document.querySelector("#private-alerts");
  const inventoryBox = document.querySelector("#private-inventory");
  const action = document.querySelector("#primary-action");
  const picker = document.querySelector("#server");
  let currentInventory;
  let selected;
  let catalogsLoaded = false;

  const headings = { home: "Resumen", infra: "Servidores y aplicaciones", sim: "Prueba de versiones",
    alerts: "Estado de soporte", import: request ? "Importar inventario de prueba" : "Revisar CSV de prueba" };

  function navigate(key, focus = true) {
    for (const item of pages) {
      if (item.dataset.page === key) {
        item.setAttribute("aria-current", "page");
        title.textContent = headings[key];
      } else item.removeAttribute("aria-current");
    }
    for (const view of document.querySelectorAll("[data-view]")) view.hidden = view.dataset.view !== key;
    document.querySelector(".desk").scrollTop = 0;
    if (focus) title.focus({ preventScroll: true });
    if (key === "sim" && currentInventory?.components.length && !catalogsLoaded) {
      catalogsLoaded = true;
      simulator.loadCatalogs();
    }
  }
  pages.forEach(item => item.onclick = () => navigate(item.dataset.page));

  function simulate(id) {
    if (picker.value !== id) {
      picker.value = id;
      picker.dispatchEvent(new Event("change"));
    }
    navigate("sim");
  }

  function inspect(id) {
    selected = id;
    window.renderWayAheadInventory(inventoryBox, currentInventory, id, inspect);
  }
  document.querySelector("#simulate-server").onclick = () => simulate(selected);

  function render(inventory, support) {
    currentInventory = inventory;
    const { servers, systems, components } = inventory;
    const empty = !components.length;
    simulator.setInventory(inventory);
    document.querySelector("#simulation-form").hidden = empty;
    document.querySelector("#empty-sim").hidden = !empty;
    document.querySelector("#simulate-server").hidden = empty;
    document.querySelector("#manage").hidden = empty;
    const priorities = support?.alerts.filter(urgent);
    const count = priorities?.length;
    const missing = support?.alerts.filter(a => a.status === "unknown").length;
    const hasAlerts = count > 0;
    summary.textContent = empty ? "Comienza con un inventario ficticio para explorar el simulador." :
      !support ? "No se pudo consultar el estado del soporte." :
      (hasAlerts ? priorities.map(item => item.component_name + " " + item.version + (item.status === "ended" ? " ya no tiene soporte." : " está cerca del fin de soporte.")).slice(0, 2).join(" ") : "Sin avisos prioritarios según el catálogo.") +
      (missing ? " Pendientes de verificación manual: " + missing + "." : "");
    action.hidden = !empty;
    action.textContent = "Cargar inventario →";
    action.onclick = () => navigate("import");
    metrics.replaceChildren();
    for (const [name, value, key] of [["Servidores", servers.length, "infra"], ["Aplicaciones", systems.length, "infra"],
      ["Componentes", components.length, "infra"], [count === 1 ? "Alerta prioritaria" : "Alertas prioritarias", count ?? "—", "alerts"]]) {
      const metric = element("div", key === "alerts" && hasAlerts ? "urgent" : "", "");
      metric.append(element("strong", "", value), element("span", "", name));
      metrics.append(metric);
    }
    list.replaceChildren();
    document.querySelector("#freshness").textContent = support ?
      "Catálogo de PHP consultado el " + support.catalog.consulted_on + (support.catalog.stale ? " · Puede estar desactualizado." : "") : "";
    for (const server of servers) {
      const related = systems.filter(s => s.server_id === server.id);
      const issues = support?.alerts.filter(a => a.server_id === server.id && urgent(a));
      const row = element("div", "overview-row", "");
      const info = element("div", "", "");
      info.append(element("strong", "", server.alias), element("p", "subtle", related.map(a => a.alias).join(" · ")));
      const badge = element("span", issues?.length ? "priority" : "", !issues ? "Sin evaluación" :
        issues.length ? issues.map(i => i.component_name + " " + i.version).join(", ") + " · Revisar" : "Sin avisos prioritarios");
      row.append(info, badge);
      list.append(row);
    }
    if (empty) {
      list.textContent = inventoryBox.textContent = "No hay servidores registrados.";
      alertsBox.textContent = "Carga el inventario de ejemplo para ver los avisos.";
    } else {
      inspect(servers[0].id);
      if (support) showAlerts(support);
      else alertsBox.textContent = "No se pudo consultar el catálogo de soporte. Inténtalo más tarde.";
    }
  }

  function showAlerts(data) {

    alertsBox.replaceChildren();

    const catalogNotice = data.catalog.stale
      ? `La última consulta es del ${data.catalog.consulted_on}. Los datos pueden estar desactualizados.`
      : `Última consulta: ${data.catalog.consulted_on}.`;
    alertsBox.append(element("p", data.catalog.stale ? "notice" : "subtle", catalogNotice));
    if (!data.alerts.length) {
      alertsBox.append(element("p", "subtle", "Carga el ejemplo de demostración para ver los avisos de soporte."));
      return;
    }
    const urgentCount = data.alerts.filter(urgent).length;
    const summary = element("p", "alert-summary", `${urgentCount} ${urgentCount === 1 ? "aviso prioritario" : "avisos prioritarios"} · ${data.alerts.length} componentes evaluados`);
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
    for (const server of currentInventory.servers) {
      const serverAlerts = data.alerts.filter((item) => item.server_id === server.id);
      if (!serverAlerts.length) continue;
      const group = element("section", "alert-server", "");
      group.append(element("h3", "", server.alias));
      const appNames = currentInventory.systems.filter((item) => item.server_id === server.id).map((item) => item.alias);
      group.append(element("p", "subtle", appNames.join(" · ")));
      const priority = serverAlerts.filter(urgent);
      const vendor = serverAlerts.filter((item) => item.status === "unknown" && item.source?.url);
      const other = serverAlerts.filter((item) => item.status === "unknown" && !item.source?.url);
      const supported = serverAlerts.filter((item) => item.status === "supported");
      if (priority.length) {
        group.append(element("h4", "alert-heading", "Atención prioritaria"));
        for (const alert of priority) group.append(renderAlert(alert, "danger"));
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
      const test = element("button", "secondary-button", "Simular en " + server.alias + " →");
      test.onclick = () => simulate(server.id);
      group.append(test);
      alertsBox.append(group);
    }
    alertsBox.append(element("p", "subtle", `Evaluado el ${data.as_of}. Verifica la fuente antes de actuar.`));
  }

  return { render, navigate };
}
