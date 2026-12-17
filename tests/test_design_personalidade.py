"""Regressão onda 2 (16/12/2026): mesmo esqueleto do inbox-zero — personalidade própria (balcão)."""

from pathlib import Path


def test_camada_de_personalidade_presente():
    raiz = Path(__file__).resolve().parents[1]
    # Fechamento 17/12/2026: CSS extraído para panel/styles.css (tokens);
    # a camada de personalidade vive lá, o HTML só a referencia.
    html = (raiz / "panel/index.html").read_text(encoding="utf-8")
    html += (raiz / "panel/styles.css").read_text(encoding="utf-8")
    assert "Personalidade onda 2" in html
    assert "balcão de atendimento" in html
