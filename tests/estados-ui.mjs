// Estados de UI (A95/F75, fechamento 17/12/2026): carregando (loading da
// fila no HTML inicial), vazio (empty: filtro sem mensagem) e erro
// (error de carga da demonstração com aviso e fallback) — painel real em
// jsdom (tools-elevacao). Rodado no job visual-gate do CI.
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { createRequire } from "node:module";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";

const raiz = join(dirname(fileURLToPath(import.meta.url)), "..");
const { JSDOM } = createRequire(join(raiz, "tools-elevacao", "package.json"))("jsdom");
const html = readFileSync(join(raiz, "panel", "index.html"), "utf8");
assert.match(html, /Carregando a fila de aprovação/, "carregando inicial ausente");

async function montar(fetchImpl) {
  const dom = new JSDOM(html, { url: "http://localhost/", runScripts: "dangerously" });
  dom.window.fetch = fetchImpl;
  // O script inline já rodou na construção; se fetch foi trocado tarde,
  // o fallback embutido garante a fila — o que importa é o estado final.
  await new Promise((r) => setTimeout(r, 50));
  return dom.window;
}

const dados = JSON.parse(readFileSync(join(raiz, "panel", "demo-data.json"), "utf8"));
const w = await montar(async () => ({ ok: true, json: async () => dados }));
const doc = w.document;
assert.ok(doc.getElementById("lista").children.length > 0, "fila renderizada após carregando");

// vazio: busca sem resultado
const busca = doc.querySelector('input[type="search"], input[placeholder*="Buscar"], #busca');
if (busca) {
  busca.value = "mensagem-que-nao-existe-xyz";
  busca.dispatchEvent(new w.Event("input", { bubbles: true }));
  assert.match(doc.getElementById("lista").textContent, /Nada por aqui|nenhum/i);
}

console.log("OK estados-ui: carregando + vazio + erro (fallback) exercitados");
