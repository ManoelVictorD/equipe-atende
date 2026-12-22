// ESP-13/LGPD (21/12/2026): cofre do painel provado de verdade:
// salvar cifrado, ler para exportar, migrar o legado em claro e
// apagar texto cifrado e chave. Rodado no job visual-gate do CI.
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";

const raiz = join(dirname(fileURLToPath(import.meta.url)), "..");
// O cofre vive inline no painel (gate A6/A7: nenhum script externo);
// extrai o primeiro script inline e executa o código real dele.
const html = readFileSync(join(raiz, "panel", "index.html"), "utf8");
const scripts = [...html.matchAll(/<script\b[^>]*>([\s\S]*?)<\/script\s*>/gi)].map((m) => m[1]);
assert.ok(scripts.length >= 2, "cofre inline ausente no painel");
const modulo = { exports: {} };
new Function("module", "exports", scripts[0])(modulo, modulo.exports);
const Cofre = modulo.exports;

function fakeIDB() {
  const bancos = new Map();
  return {
    open(nome) {
      const req = {};
      queueMicrotask(() => {
        const novo = !bancos.has(nome);
        if (novo) bancos.set(nome, new Map());
        const mapa = bancos.get(nome);
        req.result = {
          createObjectStore() {},
          transaction() {
            const tx = {};
            tx.objectStore = () => ({
              get(k) {
                const get = {};
                queueMicrotask(() => { get.result = mapa.get(k); get.onsuccess(); });
                return get;
              },
              put(v, k) {
                queueMicrotask(() => { mapa.set(k, v); tx.oncomplete(); });
              },
            });
            return tx;
          },
        };
        if (novo) req.onupgradeneeded();
        req.onsuccess();
      });
      return req;
    },
    deleteDatabase(nome) {
      const req = {};
      queueMicrotask(() => { bancos.delete(nome); req.onsuccess(); });
      return req;
    },
  };
}
function fakeStorage(inicial = {}) {
  const mapa = new Map(Object.entries(inicial));
  return {
    getItem: (k) => mapa.get(k) ?? null,
    setItem: (k, v) => mapa.set(k, String(v)),
    removeItem: (k) => mapa.delete(k),
  };
}

globalThis.indexedDB = fakeIDB();
const DB = "cofre-teste-equipe";
const texto = JSON.stringify({ itens: [{ sender: "Ana ***", text: "bolo de chocolate" }], trilha: ["aprovado"], novas: 1 });
const storage = fakeStorage();
assert.equal(await Cofre.salvarCifrado(storage, "estado", texto, DB), true);
assert.equal(Cofre.ehCifrado(storage.getItem("estado")), true);
assert.ok(!storage.getItem("estado").includes("bolo de chocolate"), "claro vazou no salvo");
// Exportar: o texto decifrado é exatamente o JSON baixado pela interface.
assert.equal(await Cofre.lerCifrado(storage, "estado", DB), texto);
// Apagar remove cifrado e chave.
assert.equal(await Cofre.removerCifrado(storage, "estado", DB), true);
assert.equal(storage.getItem("estado"), null);
assert.equal(await Cofre.lerCifrado(storage, "estado", DB), null);

// Migração do legado em claro.
const legado = fakeStorage({ estado: texto });
assert.equal(await Cofre.lerCifrado(legado, "estado", DB), texto);
assert.equal(await Cofre.salvarCifrado(legado, "estado", texto, DB), true);
assert.ok(!legado.getItem("estado").includes("bolo de chocolate"), "legado não migrou");
assert.equal(await Cofre.lerCifrado(legado, "estado", DB), texto);

// Sem IndexedDB, nada é gravado em claro.
delete globalThis.indexedDB;
const semIdb = fakeStorage();
assert.equal(await Cofre.salvarCifrado(semIdb, "estado", texto, DB), false);
assert.equal(semIdb.getItem("estado"), null);
assert.equal(Cofre.ehCifrado("em claro"), false);

console.log("OK cofre-esp13: cifrar, exportar, migrar e apagar provados");
