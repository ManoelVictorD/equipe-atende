// Cofre local do painel (ESP-13/LGPD, 21/12/2026). Mesmo molde dos
// repos web: AES-GCM 256, chave não extraível no IndexedDB, só texto
// cifrado no localStorage. Carregado como script clássico do painel.
(function (global) {
  'use strict';
  // Cofre local (ESP-13/LGPD, 21/12/2026): estado persistido só cifrado.
  // AES-GCM 256, chave não extraível no IndexedDB do aparelho; o
  // localStorage guarda só o texto cifrado. Protege contra leitura casual
  // do perfil/backup, não contra aparelho desbloqueado. Sem WebCrypto ou
  // IndexedDB, nada é gravado em claro (sessão em memória, exportação
  // segue disponível). Legado em claro migra na primeira gravação.
  const enc = new TextEncoder();
  const dec = new TextDecoder();
  function paraB64(buf) {
    const bytes = new Uint8Array(buf);
    let s = '';
    for (let i = 0; i < bytes.length; i += 0x8000) s += String.fromCharCode(...bytes.subarray(i, i + 0x8000));
    return btoa(s);
  }
  function deB64(s) {
    const bin = atob(s);
    const bytes = new Uint8Array(bin.length);
    for (let i = 0; i < bin.length; i += 1) bytes[i] = bin.charCodeAt(i);
    return bytes;
  }
  function ehCifrado(bruto) {
    try {
      const o = JSON.parse(bruto);
      return Boolean(o) && o.__cofre === 1 && typeof o.iv === 'string' && typeof o.ct === 'string';
    } catch { return false; }
  }
  async function cifrarComChave(chave, texto) {
    const iv = crypto.getRandomValues(new Uint8Array(12));
    const ct = await crypto.subtle.encrypt({ name: 'AES-GCM', iv }, chave, enc.encode(texto));
    return JSON.stringify({ __cofre: 1, iv: paraB64(iv), ct: paraB64(ct) });
  }
  async function decifrarComChave(chave, bruto) {
    const o = JSON.parse(bruto);
    const claro = await crypto.subtle.decrypt({ name: 'AES-GCM', iv: deB64(o.iv) }, chave, deB64(o.ct));
    return dec.decode(claro);
  }
  function pedidoIDB(criar) {
    return new Promise((resolve, reject) => {
      const req = criar();
      req.onerror = () => reject(req.error ?? new Error('IndexedDB falhou'));
      req.onsuccess = () => resolve(req.result);
    });
  }
  async function chaveDoAparelho(dbNome) {
    if (typeof indexedDB === 'undefined' || !crypto?.subtle) throw new Error('WebCrypto/IndexedDB indisponível');
    const db = await new Promise((resolve, reject) => {
      const req = indexedDB.open(dbNome, 1);
      req.onupgradeneeded = () => req.result.createObjectStore('chaves');
      req.onerror = () => reject(req.error ?? new Error('IndexedDB falhou'));
      req.onsuccess = () => resolve(req.result);
    });
    const existente = await pedidoIDB(() => db.transaction('chaves', 'readonly').objectStore('chaves').get('principal'));
    if (existente) return existente;
    // Gerar fora de transação aberta (molde simples-hibrido, CI 19/12/2026).
    const chave = await crypto.subtle.generateKey({ name: 'AES-GCM', length: 256 }, false, ['encrypt', 'decrypt']);
    await new Promise((resolve, reject) => {
      const tx = db.transaction('chaves', 'readwrite');
      tx.objectStore('chaves').put(chave, 'principal');
      tx.oncomplete = () => resolve();
      tx.onerror = () => reject(tx.error ?? new Error('IndexedDB falhou'));
    });
    return chave;
  }
  async function cifrarTexto(texto, dbNome) {
    try { return await cifrarComChave(await chaveDoAparelho(dbNome), texto); } catch { return null; }
  }
  async function decifrarTexto(bruto, dbNome) {
    if (!ehCifrado(bruto)) return null;
    try { return await decifrarComChave(await chaveDoAparelho(dbNome), bruto); } catch { return null; }
  }
  async function salvarCifrado(storage, chave, texto, dbNome) {
    const cifrado = await cifrarTexto(texto, dbNome);
    if (!cifrado) return false;
    try { storage.setItem(chave, cifrado); return true; } catch { return false; }
  }
  async function lerCifrado(storage, chave, dbNome) {
    let bruto;
    try { bruto = storage.getItem(chave); } catch { return null; }
    if (!bruto) return null;
    return ehCifrado(bruto) ? decifrarTexto(bruto, dbNome) : bruto;
  }
  function apagarCofre(dbNome) {
    if (typeof indexedDB === 'undefined') return Promise.resolve(false);
    return new Promise((resolve) => {
      const req = indexedDB.deleteDatabase(dbNome);
      req.onsuccess = () => resolve(true);
      req.onerror = () => resolve(false);
      req.onblocked = () => resolve(false);
    });
  }
  async function removerCifrado(storage, chave, dbNome) {
    try { storage.removeItem(chave); } catch { /* segue para a chave */ }
    await apagarCofre(dbNome);
    try { return storage.getItem(chave) === null; } catch { return true; }
  }
  global.CofreLocal = { ehCifrado, cifrarComChave, decifrarComChave, cifrarTexto,
    decifrarTexto, salvarCifrado, lerCifrado, apagarCofre, removerCifrado };
  if (typeof module !== 'undefined' && module.exports) module.exports = global.CofreLocal;
})(typeof window !== 'undefined' ? window : globalThis);
