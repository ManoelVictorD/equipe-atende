"""ESP-13/LGPD (21/12/2026): painel persiste só cifrado.

Prova estrutural no pytest; a prova executável do cofre (cifrar,
exportar, migrar, apagar) roda em tests/cofre-esp13.mjs no CI.
"""

import base64
import hashlib
from html.parser import HTMLParser
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
HTML = (RAIZ / "panel" / "index.html").read_text(encoding="utf-8")
COFRE = HTML  # cofre inline no painel (gate A6/A7: sem script externo)


class _ExtratorScripts(HTMLParser):
    """Scripts inline via parser HTML de verdade, sem regex de tag
    (alerta CodeQL py/bad-tag-filter). O parser trata o conteúdo de
    script como CDATA e entrega o texto exato, como o navegador."""

    def __init__(self):
        super().__init__(convert_charrefs=False)
        self.scripts = []
        self._atual = None

    def handle_starttag(self, tag, attrs):
        if tag == "script":
            self._atual = []

    def handle_endtag(self, tag):
        if tag == "script" and self._atual is not None:
            self.scripts.append("".join(self._atual))
            self._atual = None

    def handle_data(self, data):
        if self._atual is not None:
            self._atual.append(data)


def _scripts_inline():
    extrator = _ExtratorScripts()
    extrator.feed(HTML)
    extrator.close()
    return extrator.scripts


def test_cofre_aes_gcm_chave_nao_extraivel():
    assert "AES-GCM" in COFRE
    assert "generateKey({ name: 'AES-GCM', length: 256 }, false" in COFRE
    assert "__cofre" in COFRE


def test_painel_nao_grava_estado_em_claro():
    assert "localStorage.setItem" not in HTML
    assert "salvarCifrado" in HTML
    assert "lerCifrado" in HTML
    assert "removerCifrado" in HTML


def test_exportar_e_apagar_na_interface():
    assert 'id="btn-exportar"' in HTML
    assert 'id="btn-apagar"' in HTML
    assert "equipe-atende-dados.json" in HTML


def test_csp_hashes_dos_inline_sem_script_externo():
    scripts = _scripts_inline()
    assert len(scripts) == 2
    for script in scripts:
        esperado = base64.b64encode(hashlib.sha256(script.encode()).digest()).decode()
        assert f"'sha256-{esperado}'" in HTML
    assert "<script src=" not in HTML


def test_ci_roda_a_prova_executavel_do_cofre():
    ci = (RAIZ / ".github" / "workflows" / "ci.yml").read_text(encoding="utf-8")
    assert "node tests/cofre-esp13.mjs" in ci
