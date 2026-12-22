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
// Extração estrutural dos scripts inline, sem regex de tag (alerta
// CodeQL js/bad-tag-filter: regex de tag não casa fechamento com
// espaço, quebra de linha e lixo antes do ">"). Varredura manual
// seguindo a regra do HTML: abertura do elemento script seguida de
// espaço, "/" ou ">", atributos com aspas respeitadas, e fechamento
// apropriado seguido de espaço, "/" ou ">" (o restante da tag de
// fechamento é ignorado, como faz o navegador).
function extrairScriptsInline(documento) {
  const delimitador = (c) => c === undefined || " \t\n\f\r/>".includes(c);
  const nomeEm = (i, fechamento) => {
    const inicio = i + (fechamento ? 2 : 1);
    if (fechamento && documento[i + 1] !== "/") return false;
    for (let k = 0; k < 6; k += 1) {
      if (documento[inicio + k]?.toLowerCase() !== "script"[k]) return false;
    }
    return delimitador(documento[inicio + 6]);
  };
  const fimDaTag = (i) => {
    let aspas = null;
    for (let j = i; j < documento.length; j += 1) {
      const c = documento[j];
      if (aspas) { if (c === aspas) aspas = null; }
      else if (c === '"' || c === "'") aspas = c;
      else if (c === ">") return j;
    }
    return -1;
  };
  const encontrados = [];
  let i = 0;
  while (i < documento.length) {
    const abertura = documento.indexOf("<", i);
    if (abertura < 0) break;
    if (documento.startsWith("<!--", abertura)) {
      const fimComentario = documento.indexOf("-->", abertura + 4);
      if (fimComentario < 0) break;
      i = fimComentario + 3;
      continue;
    }
    if (!nomeEm(abertura, false)) { i = abertura + 1; continue; }
    const fimAbertura = fimDaTag(abertura);
    if (fimAbertura < 0) break;
    let j = fimAbertura + 1;
    let fechamento = -1;
    while (j < documento.length) {
      const candidato = documento.indexOf("<", j);
      if (candidato < 0) break;
      if (nomeEm(candidato, true)) { fechamento = candidato; break; }
      j = candidato + 1;
    }
    if (fechamento < 0) break;
    encontrados.push(documento.slice(fimAbertura + 1, fechamento));
    const fimFechamento = fimDaTag(fechamento);
    if (fimFechamento < 0) break;
    i = fimFechamento + 1;
  }
  return encontrados;
}
const scripts = extrairScriptsInline(html);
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
