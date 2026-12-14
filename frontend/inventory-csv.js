import Papa from "papaparse";

export const CSV_HEADERS = [
  "record_type", "id", "alias", "server_id", "system_ids",
  "product_key", "component_type", "version", "internal_version", "source_id", "target_id",
];
const MAX_BYTES = 500000;
const MAX_ROWS = 500;
const textProblem = /[<>\x00-\x1f\x7f]/;
const formulaStart = /^\s*[=+@-]/;

function checkValue(value, row) {
  if (value.length > 100 || textProblem.test(value) || formulaStart.test(value)) {
    throw new Error(`Fila ${row}: hay un valor inválido.`);
  }
}

function requireFields(fields, required, row, optional = []) {
  for (const field of Object.keys(fields)) {
    if (required.includes(field) ? !fields[field] :
        !optional.includes(field) && fields[field] !== "") {
      throw new Error(`Fila ${row}: revisa los campos de ${fields.record_type}.`);
    }
  }
}

export function decodeCsv(bytes) {
  if (!(bytes instanceof ArrayBuffer) || bytes.byteLength < 1 || bytes.byteLength > MAX_BYTES) {
    throw new Error("El CSV debe ocupar entre 1 y 500 000 bytes.");
  }
  try {
    return new TextDecoder("utf-8", { fatal: true }).decode(bytes).replace(/^\uFEFF/, "");
  } catch {
    throw new Error("El archivo debe estar en UTF-8.");
  }
}

export function parseInventoryCsv(text) {
  if (typeof text !== "string" || text.includes("\0")) {
    throw new Error("El archivo CSV contiene datos inválidos.");
  }
  const parsed = Papa.parse(text, {
    delimiter: ",", header: false, skipEmptyLines: "greedy", dynamicTyping: false,
    quoteChar: '"', escapeChar: '"',
  });
  if (parsed.errors.length) throw new Error("El CSV tiene comillas o filas inválidas.");
  const [header, ...rows] = parsed.data;
  if (!header || header.length !== CSV_HEADERS.length ||
      !header.every((value, index) => value === CSV_HEADERS[index])) {
    const column = CSV_HEADERS.findIndex((value, index) => header?.[index] !== value);
    const detail = column >= 0
      ? ` En la columna ${column + 1} se esperaba "${CSV_HEADERS[column]}" y aparece "${String(header?.[column] ?? "vacía").slice(0, 40)}".`
      : ` Se esperaban ${CSV_HEADERS.length} columnas y se encontraron ${header?.length ?? 0}.`;
    throw new Error(`Los encabezados no coinciden con la plantilla reducida.${detail} Descarga la plantilla de nuevo.`);
  }
  if (!rows.length || rows.length > MAX_ROWS) {
    throw new Error("El CSV debe tener entre 1 y 500 filas.");
  }
  const inventory = { schema_version: 1, servers: [], systems: [], components: [], dependencies: [] };
  rows.forEach((cells, index) => {
    const row = index + 2;
    if (cells.length !== CSV_HEADERS.length) throw new Error(`Fila ${row}: número de columnas incorrecto.`);
    const fields = Object.fromEntries(CSV_HEADERS.map((name, column) => [name, cells[column]]));
    for (const value of cells) checkValue(value, row);
    switch (fields.record_type) {
      case "SERVER":
        requireFields(fields, ["record_type", "id", "alias"], row);
        inventory.servers.push({ id: fields.id, alias: fields.alias });
        break;
      case "SYSTEM":
        requireFields(fields, ["record_type", "id", "alias", "server_id"], row);
        inventory.systems.push({ id: fields.id, alias: fields.alias, server_id: fields.server_id });
        break;
      case "COMPONENT":
        requireFields(fields, ["record_type", "id", "alias", "server_id", "system_ids", "version"], row, ["product_key", "component_type", "internal_version"]);
        const component = {
          id: fields.id, name: fields.alias, server_id: fields.server_id,
          system_ids: fields.system_ids.split("|"), product_key: fields.product_key || null,
          version: fields.version,
        };
        if (fields.component_type) component.component_type = fields.component_type;
        if (fields.internal_version) component.internal_version = fields.internal_version;
        inventory.components.push(component);
        break;
      case "DEPENDENCY":
        requireFields(fields, ["record_type", "id", "source_id", "target_id"], row);
        inventory.dependencies.push({ id: fields.id, source_id: fields.source_id, target_id: fields.target_id });
        break;
      default:
        throw new Error(`Fila ${row}: tipo de registro desconocido.`);
    }
  });
  return inventory;
}
