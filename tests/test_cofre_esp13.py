"""ESP-13/LGPD (21/12/2026): painel persiste só cifrado.

Prova estrutural no pytest; a prova executável do cofre (cifrar,
exportar, migrar, apagar) roda em tests/cofre-esp13.mjs no CI.
"""

import base64
import hashlib
import re
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
HTML = (RAIZ / "panel" / "index.html").read_text(encoding="utf-8")
COFRE = HTML  # cofre inline no painel (gate A6/A7: sem script externo)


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
    scripts = re.findall(r"<script\b[^>]*>(.*?)</script\s*>", HTML, re.S | re.I)
    assert len(scripts) == 2
    for script in scripts:
        esperado = base64.b64encode(hashlib.sha256(script.encode()).digest()).decode()
        assert f"'sha256-{esperado}'" in HTML
    assert "<script src=" not in HTML


def test_ci_roda_a_prova_executavel_do_cofre():
    ci = (RAIZ / ".github" / "workflows" / "ci.yml").read_text(encoding="utf-8")
    assert "node tests/cofre-esp13.mjs" in ci
