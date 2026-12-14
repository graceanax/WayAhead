import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import test from "node:test";
import { decodeCsv, parseInventoryCsv } from "../frontend/inventory-csv.js";

const template = readFileSync(new URL("../frontend/inventory-template.csv", import.meta.url), "utf8");

test("la plantilla crea un inventario compatible con el backend", () => {
  const inventory = parseInventoryCsv(template);
  assert.equal(inventory.servers.length, 2);
  assert.equal(inventory.systems.length, 2);
  assert.equal(inventory.components.length, 14);
  assert.equal(inventory.dependencies.length, 12);
  assert.equal(inventory.components.find((item) => item.id === "php-demo").version, "7.4.33");
  assert.equal(inventory.components.find((item) => item.id === "botones-demo").internal_version, "2022020801");
  assert.equal(inventory.components.find((item) => item.id === "edumy-demo").component_type, "theme");
  assert.equal(inventory.components.find((item) => item.id === "smtp-shop").version, "4.10.0");
});

test("acepta comas dentro de un alias entre comillas", () => {
  const inventory = parseInventoryCsv(template.replace("demo-lms", '"Servidor, demo"'));
  assert.equal(inventory.servers[0].alias, "Servidor, demo");
});

test("rechaza encabezados duplicados y fórmulas", () => {
  assert.throws(() => parseInventoryCsv(template.replace("target_id", "source_id")), /columna 11.*target_id/);
  assert.throws(() => parseInventoryCsv(template.replace("demo-lms", "=1+1")), /valor inválido/);
});

test("rechaza UTF-8 inválido y filas incompletas", () => {
  assert.throws(() => decodeCsv(new Uint8Array([0xff]).buffer), /UTF-8/);
  assert.throws(() => parseInventoryCsv(template.replace("SERVER,server-demo,demo-lms,,,,,,,,", "SERVER,server-demo,demo-lms")), /columnas/);
});
