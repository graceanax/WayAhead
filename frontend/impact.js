"use strict";

function impactElement(tag, className, value) {
  const node = document.createElement(tag);
  node.className = className;
  node.textContent = value;
  return node;
}

function impactLink(url, label) {
  if (typeof url !== "string" || !url.startsWith("https://")) return null;
  const link = impactElement("a", "source-link", label);
  link.href = url;
  link.target = "_blank";
  link.rel = "noopener noreferrer";
  return link;
}

function impactCard(title, detail, kind, url) {
  const card = impactElement("article", `impact-card ${kind}`, "");
  card.append(impactElement("h4", "", title), impactElement("p", "", detail));
  const link = impactLink(url, "Consultar fuente ↗");
  if (link) card.append(link);
  return card;
}

function downloadImpactReport(data) {
  const report = document.implementation.createHTMLDocument("Informe de simulación · WayAhead");
  report.documentElement.lang = "es";
  const style = report.createElement("style");
  style.textContent = "body{font:16px/1.5 system-ui,sans-serif;max-width:850px;margin:40px auto;padding:0 24px;color:#172b36}h1{color:#126f63}h2{margin-top:32px;border-bottom:1px solid #cbd8d4;padding-bottom:6px}li{margin:8px 0}a{color:#126f63}small{color:#526870}.notice{background:#fff7e6;padding:12px;border-radius:8px}table{border-collapse:collapse;width:100%}th,td{border:1px solid #cbd8d4;padding:8px;text-align:left;vertical-align:top}@media print{body{margin:0;max-width:none}a{overflow-wrap:anywhere}}";
  report.head.append(style);
  const add = (parent, tag, value) => {
    const item = report.createElement(tag);
    item.textContent = value;
    parent.append(item);
    return item;
  };
  const link = (parent, url, label) => {
    if (typeof url !== "string" || !url.startsWith("https://")) return;
    const anchor = add(parent, "a", label);
    anchor.href = url;
    anchor.rel = "noopener noreferrer";
  };
  add(report.body, "h1", "Informe de simulación · WayAhead");
  add(report.body, "small", `Generado el ${new Date().toLocaleString("es-GT")} · Inventario sin cambios`);
  add(report.body, "p", `Servidor: ${data.scope?.server_alias || "No indicado"}. Aplicaciones relacionadas: ${(data.scope?.affected_system_aliases || []).join(", ") || "No indicadas"}.`);
  add(report.body, "p", `Resultado: ${data.result === "blocked" ? "Hay bloqueos" : data.result === "unknown" ? "Faltan comprobaciones" : "Sin conflictos conocidos"}.`);
  add(report.body, "p", "Este informe orienta una prueba. No confirma que sea seguro actualizar en producción.").className = "notice";
  add(report.body, "h2", "Versiones probadas");
  const versions = add(report.body, "ul", "");
  for (const item of [data, ...(data.scenario_changes || [])]) {
    add(versions, "li", `${item.target_name || item.name || "Componente"}: ${item.current_version} → ${item.target_version}`);
  }
  if (data.compatibility?.length) {
    add(report.body, "h2", "Compatibilidad por componente");
    const table = report.createElement("table");
    const header = table.insertRow();
    for (const title of ["Componente", "Resultado", "Requisito", "Qué comprobar"]) add(header, "th", title);
    for (const item of data.compatibility) {
      const row = table.insertRow();
      for (const value of [item.name + " " + item.version, item.status,
                           (item.requirements || []).join("; "), item.action]) add(row, "td", value || "");
      link(row.cells[2], item.reference, "Fuente ↗");
    }
    report.body.append(table);
  }
  for (const [title, issues] of [["Bloqueos", data.blockers], ["Comprobaciones pendientes", data.unknowns]]) {
    if (!issues?.length) continue;
    add(report.body, "h2", title);
    const list = add(report.body, "ul", "");
    for (const item of issues) {
      const entry = add(list, "li", item.reason + " ");
      link(entry, item.reference, "Consultar fuente ↗");
    }
  }
  if (data.action_report?.ai_research) {
    const research = data.action_report.ai_research;
    add(report.body, "h2", "Análisis documental preparado con Amazon Bedrock");
    add(report.body, "p", `Preparado el ${research.prepared_on} para el ejemplo. La IA no inspeccionó el servidor.`);
    const findings = add(report.body, "ul", "");
    for (const finding of research.findings) {
      const entry = add(findings, "li", finding.text + " ");
      for (const id of finding.source_ids) link(entry, research.sources[id], "Fuente ↗ ");
    }
  }
  add(report.body, "h2", "Cómo proceder");
  const steps = add(report.body, "ol", "");
  for (const step of data.action_report?.steps || data.actions || []) {
    const entry = add(steps, "li", typeof step === "string" ? step : `${step.title}. ${step.detail || ""} `);
    if (typeof step === "string") continue;
    for (const guide of step.guides || [{ url: step.source_url, label: step.source_label || "Fuente" }]) {
      link(entry, guide.url, `${guide.label} ↗ `);
    }
    link(entry, step.alternative_url, "Alternativa ↗");
  }
  const content = "<!doctype html>\n" + report.documentElement.outerHTML;
  const url = URL.createObjectURL(new Blob([content], { type: "text/html;charset=utf-8" }));
  const anchor = document.createElement("a");
  const alias = (data.scope?.server_alias || "simulacion").replace(/[^a-zA-Z0-9_-]/g, "-").slice(0, 40);
  anchor.href = url;
  anchor.download = `WayAhead-${alias}-${new Date().toISOString().slice(0, 10)}.html`;
  document.body.append(anchor);
  anchor.click();
  anchor.remove();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}

function dependencyMap(inventory, data, proposed) {
  const byId = new Map(inventory.components.map(item => [item.id, item]));
  const section = impactElement("section", "dependency-map");
  const bar = impactElement("div", "map-heading");
  const title = impactElement("h3", "", "Mapa de dependencias");
  const reset = impactElement("button", "", "Volver a " + byId.get(data.component_id).name);
  reset.type = "button";
  bar.append(title, reset);
  const graph = impactElement("div", "dependency-graph");
  const help = impactElement("p", "map-help", "Selecciona un componente para explorar sus conexiones. Cada flecha va de un componente al que necesita para funcionar.");
  section.append(bar, help, graph);

  function draw(id, focus) {
    const item = byId.get(id);
    const incoming = [], outgoing = [];
    for (const edge of inventory.dependencies) {
      if (edge.target_id === id && byId.has(edge.source_id)) incoming.push(byId.get(edge.source_id));
      if (edge.source_id === id && byId.has(edge.target_id)) outgoing.push(byId.get(edge.target_id));
    }
    reset.hidden = id === data.component_id;
    graph.replaceChildren();
    const column = (label, entries, center = false) => {
      const group = impactElement("div", "map-column");
      group.append(impactElement("h4", "", label));
      const stack = impactElement("div", "map-stack");
      for (const component of entries) {
        const key = component.id;
        const card = impactElement(center ? "div" : "button", "map-node");
        if (center) {
          card.tabIndex = -1;
          card.setAttribute("role", "group");
          card.setAttribute("aria-label", "En foco: " + component.name);
        } else {
          card.type = "button";
          card.onclick = () => draw(key, true);
        }
        const version = proposed.has(key) ? component.version + " → " + proposed.get(key) : component.version;
        const info = impactElement("div", "node-info");
        info.append(impactElement("strong", "", component.name), impactElement("span", "", version));
        card.append(info);
        if (data.blockers.some(issue => issue.component_id === key)) {
          card.append(impactElement("span", "node-tag stop", "Bloqueo"));
        } else if (data.unknowns.some(issue => issue.component_id === key)) {
          card.append(impactElement("span", "node-tag check", "Revisar"));
        } else if (proposed.has(key)) {
          card.append(impactElement("span", "node-tag", "Cambio"));
        }
        stack.append(card);
      }
      if (!entries.length) stack.append(impactElement("p", "no-edges", "Sin vínculos registrados"));
      group.append(stack);
      graph.append(group);
    };
    column("Dependen de " + item.name, incoming);
    column("En foco", [item], true);
    column(item.name + " necesita", outgoing);
    if (focus) graph.querySelector("[tabindex]").focus({ preventScroll: true });
  }
  reset.onclick = () => draw(data.component_id, true);
  draw(data.component_id, false);
  return section;
}

function compatibilityTable(rows) {
  const section = impactElement("section", "compatibility");
  section.append(impactElement("h3", "", "Compatibilidad por componente"),
    impactElement("p", "impact-help", "Comparamos las versiones propuestas con los requisitos publicados. Cumplir los mínimos no garantiza que todas las funciones estén probadas."));
  const table = impactElement("table", "checks");
  const titles = ["Componente", "Resultado", "Requisitos y versiones", "Qué hacer en la copia"];
  const header = table.createTHead().insertRow();
  for (const name of titles) {
    const th = impactElement("th", "", name);
    th.scope = "col";
    header.append(th);
  }
  const labels = { blocked: "No cumple", untested: "Fuera del rango probado", unknown: "Sin datos", pass: "Cumple" };
  const order = Object.keys(labels);
  const body = table.createTBody();
  for (const row of [...rows].sort((a,b) => order.indexOf(a.status) - order.indexOf(b.status))) {
    const tr = body.insertRow();
    const component = impactElement("th", "", row.name);
    component.scope = "row";
    component.append(impactElement("small", "", row.version));
    tr.append(component);
    tr.insertCell().append(impactElement("span", "check-status " + row.status, labels[row.status]));
    const details = tr.insertCell();
    for (const requirement of row.requirements) details.append(impactElement("div", "", requirement));
    const source = impactLink(row.reference, "Fuente ↗");
    if (source) details.append(source);
    const action = tr.insertCell();
    action.textContent = row.action;
    const alternative = impactLink(row.alternative, "Ver versión propuesta ↗");
    if (alternative) action.append(alternative);
  }
  section.append(table);
  return section;
}

window.renderWayAheadImpact = function renderWayAheadImpact(box, data, planBox, inventory) {
  box.replaceChildren();
  box.className = "result impact-result";
  const blocked = data.result === "blocked";
  const uncertain = data.result === "unknown";
  const rows = data.compatibility || [];
  const outside = rows.filter(row => row.status === "untested");
  const allWithinMinimums = outside.length > 0 && outside.length === data.unknowns.length;
  const title = blocked ? "Resuelve los bloqueos antes de actualizar" :
    allWithinMinimums ? "Se cumplen los mínimos, pero faltan pruebas" :
    uncertain ? "Hay requisitos sin verificar" : "Sin conflictos conocidos";
  const tone = blocked ? "danger" : uncertain ? "warning" : "success";
  const summary = impactElement("div", "impact-summary " + tone);
  const marker = impactElement("span", "impact-marker", blocked ? "!" : uncertain ? "?" : "✓");
  marker.setAttribute("aria-hidden", "true");
  const heading = impactElement("div", "diagnosis");
  const scope = data.scope;
  const apps = scope?.affected_system_aliases || scope?.system_aliases || [];
  heading.append(impactElement("p", "impact-kicker", scope ? [scope.server_alias, ...apps].join(" · ") : "Diagnóstico"),
                 impactElement("h3", "", title),
                 impactElement("p", "", blocked ? data.blockers[0].reason :
                   allWithinMinimums ? "Fuera del rango de WordPress probado por sus autores: " + outside.map(row => row.name).join(", ") + "." :
                   uncertain ? data.unknowns[0].reason :
                   "Comprueba las funciones principales en una copia de prueba."));
  summary.append(marker, heading);
  box.append(summary);
  const report = data.action_report;
  const actions = report?.steps || data.actions || [];
  const backup = actions[0];
  const reminder = impactElement("div", "backup-reminder");
  reminder.append(impactElement("strong", "", "Antes de actualizar, haz un respaldo y comprueba que puedas restaurarlo."));
  const guide = impactLink(backup?.source_url, "Cómo hacer el respaldo ↗");
  if (guide) reminder.append(guide);
  box.append(reminder);
  const proposed = new Map();
  const changes = impactElement("div", "tested-changes");
  changes.append(impactElement("strong", "", "Simulación"));
  for (const item of [data, ...(data.scenario_changes || [])]) {
    proposed.set(item.component_id, item.target_version);
    const name = item.target_name || item.name || "Versión";
    changes.append(impactElement("span", "", name + " " + item.current_version + " → " + item.target_version));
  }
  changes.append(impactElement("small", "", "Inventario sin cambios"));
  box.append(changes);

  const counts = impactElement("div", "impact-counts", "");
  for (const [value, label, tone] of [
    [data.blockers.length, data.blockers.length === 1 ? "Bloqueo" : "Bloqueos", "danger"],
    [data.unknowns.length, data.unknowns.length === 1 ? "Comprobación pendiente" : "Comprobaciones pendientes", "warning"],
    [data.affected_system_ids.length, data.affected_system_ids.length === 1 ? "Aplicación relacionada" : "Aplicaciones relacionadas", "neutral"],
  ]) {
    const count = impactElement("div", `impact-count ${tone}`, "");
    count.append(impactElement("strong", "", String(value)), impactElement("span", "", label));
    counts.append(count);
  }
  box.append(counts);
  const names = new Map(inventory?.components.map(item => [item.id, item.name]));
  if (rows.length) box.append(compatibilityTable(rows));
  const covered = new Set(rows.filter(row => row.status !== "pass").map(row => row.component_id));
  const pending = data.unknowns.filter(issue => !covered.has(issue.component_id));
  const blockedItems = data.blockers.filter(issue => !covered.has(issue.component_id));

  if (blockedItems.length || pending.length) {
    const section = impactElement("section", "impact-block", "");
    section.append(impactElement("h3", "", "Qué debes revisar"));
    const grid = impactElement("div", "impact-grid", "");
    for (const item of blockedItems) grid.append(impactCard("Bloqueo · " + (names.get(item.component_id) || "Requisito pendiente"), item.reason, "danger", item.reference));
    for (const item of pending) grid.append(impactCard(
      item.kind === "security_notice" ? "Solo para un paso temporal" : "Revisar · " + (names.get(item.component_id) || "Compatibilidad"),
      item.reason, "warning", item.reference));
    section.append(grid);
    box.append(section);
  }

  if (names.has(data.component_id)) box.append(dependencyMap(inventory, data, proposed));

  if (report?.ai_research) {
    const research = report.ai_research;
    const section = impactElement("section", "ai-research", "");
    const researchTitle = impactElement("h3", "", "Qué indican las fuentes sobre Moodle 4.5");
    researchTitle.id = "research-title";
    researchTitle.tabIndex = -1;
    section.append(impactElement("p", "eyebrow", "✧  AMAZON BEDROCK · NOVA MICRO"),
                   researchTitle,
                   impactElement("p", "impact-help", `Análisis preparado el ${research.prepared_on} para este ejemplo a partir de las fuentes enlazadas.`));
    const findings = impactElement("div", "ai-findings", "");
    for (const item of research.findings) {
      const card = impactElement("article", "ai-finding", "");
      card.append(impactElement("p", "", item.text));
      const sourceNames = { moodle_41: "Moodle 4.1", moodle_45: "Moodle 4.5",
        botones: "Botones", edumy: "Edumy", edumy_support: "Soporte Edumy" };
      for (const sourceId of item.source_ids) {
        const link = impactLink(research.sources[sourceId], `${sourceNames[sourceId] || "Fuente"} ↗`);
        if (link) card.append(link);
      }
      findings.append(card);
    }
    section.append(findings);
    box.append(section);
  }
  const destination = planBox || box;
  if (planBox) planBox.replaceChildren();
  const plan = impactElement("section", "plan-content", "");
  if (report) plan.append(impactElement("p", "impact-help", report.summary));
  const steps = impactElement("ol", "impact-steps", "");
  for (const item of actions) {
    const step = impactElement("li", "", "");
    if (typeof item === "string") step.append(impactElement("strong", "", item));
    else step.append(impactElement("strong", "", item.title), impactElement("p", "", item.detail));
    const guides = item.guides || [{ url: item.source_url, label: item.source_label || "Ver requisito" }];
    for (const guide of guides) {
      const label = item.guides ? "Guía de respaldo · " + guide.label : guide.label;
      const link = impactLink(guide.url, label + " ↗");
      if (link) step.append(link);
    }
    const alternative = impactLink(item.alternative_url, "Ver tema Boost ↗");
    if (alternative) step.append(document.createTextNode(" · "), alternative);
    steps.append(step);
  }
  plan.append(steps);
  destination.append(plan);

  const footer = impactElement("p", "impact-footer", "La simulación orienta la investigación; confirma la documentación y prueba en una copia antes de actualizar.");
  const source = impactLink(data.version_source?.url, `Versión de destino publicada · consultada el ${data.version_source?.consulted_on}`);
  if (source) footer.append(document.createTextNode(" "), source);
  destination.append(footer);
  const download = impactElement("button", "secondary-button", "Descargar informe");
  download.type = "button";
  download.addEventListener("click", () => downloadImpactReport(data));
  destination.append(download, impactElement("p", "impact-help", "El informe se guarda como HTML en tu equipo. Puedes abrirlo y usar Imprimir para guardarlo como PDF."));
};
