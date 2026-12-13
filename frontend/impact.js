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

window.renderWayAheadImpact = function renderWayAheadImpact(box, data, planBox) {
  box.replaceChildren();
  box.className = "result impact-result";
  const blocked = data.result === "blocked";
  const title = blocked ? "Este cambio necesita pasos previos" :
    data.result === "unknown" ? "Faltan comprobaciones" : "No se encontraron conflictos conocidos";
  const summary = impactElement("div", `impact-summary ${blocked ? "danger" : data.result === "unknown" ? "warning" : "success"}`, "");
  const marker = impactElement("span", "impact-marker", blocked ? "!" : data.result === "unknown" ? "?" : "✓");
  marker.setAttribute("aria-hidden", "true");
  const heading = impactElement("div", "", "");
  heading.append(impactElement("p", "impact-kicker", blocked ? "ATENCIÓN" : "RESULTADO"),
                 impactElement("h3", "", title),
                 impactElement("p", "impact-scope", data.scope ? `En ${data.scope.server_alias} · ${data.scope.system_aliases.join(", ")}` : ""),
                 impactElement("p", "", `Versión actual ${data.current_version} → versión elegida ${data.target_version}. No se cambió el inventario.`));
  summary.append(marker, heading);
  box.append(summary);

  if (data.scenario_changes?.length) {
    const scenario = impactElement("section", "scenario-summary", "");
    scenario.append(impactElement("h3", "", "Combinación que probaste"));
    const list = impactElement("ul", "", "");
    list.append(impactElement("li", "", `${data.target_name || "Componente principal"}: ${data.current_version} → ${data.target_version}`));
    for (const item of data.scenario_changes) {
      list.append(impactElement("li", "", `${item.name}: ${item.current_version} → ${item.target_version}`));
    }
    scenario.append(list, impactElement("p", "subtle", "Son versiones de prueba; el inventario guardado conserva las originales."));
    box.append(scenario);
  }

  const counts = impactElement("div", "impact-counts", "");
  for (const [value, label, tone] of [
    [data.blockers.length, "Cambios necesarios", "danger"],
    [data.unknowns.length, "Comprobaciones pendientes", "warning"],
    [data.affected_system_ids.length, "Aplicaciones relacionadas", "neutral"],
  ]) {
    const count = impactElement("div", `impact-count ${tone}`, "");
    count.append(impactElement("strong", "", String(value)), impactElement("span", "", label));
    counts.append(count);
  }
  box.append(counts);

  if (data.blockers.length || data.unknowns.length) {
    const section = impactElement("section", "impact-block", "");
    section.append(impactElement("h3", "", "Qué debes revisar"));
    const grid = impactElement("div", "impact-grid", "");
    for (const item of data.blockers) grid.append(impactCard("Hace falta este cambio", item.reason, "danger", item.reference));
    for (const item of data.unknowns) grid.append(impactCard(
      item.kind === "security_notice" ? "Solo para un paso temporal" : "Comprobar antes de avanzar",
      item.reason, "warning", item.reference));
    section.append(grid);
    box.append(section);
  }

  const report = data.action_report;
  if (report?.ai_research) {
    const research = report.ai_research;
    const section = impactElement("section", "ai-research", "");
    section.append(impactElement("p", "eyebrow", "ANÁLISIS CON AMAZON BEDROCK"),
                   impactElement("h3", "", "Lo que encontró la IA en las fuentes"),
                   impactElement("p", "impact-help", `Preparado el ${research.prepared_on} para este ejemplo. La IA no inspeccionó el servidor.`));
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
  for (const item of report?.steps || data.actions || []) {
    const step = impactElement("li", "", "");
    step.append(impactElement("strong", "", item.title || "Siguiente paso"),
                impactElement("p", "", item.detail || item));
    const link = impactLink(item.source_url, `${item.source_label || "Ver requisito"} ↗`);
    if (link) step.append(link);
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
};
