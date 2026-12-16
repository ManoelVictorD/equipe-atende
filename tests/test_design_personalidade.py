"""Regressão onda 2 (16/12/2026): mesmo esqueleto do inbox-zero — personalidade própria (balcão)."""

from pathlib import Path


def test_camada_de_personalidade_presente():
    html = (Path(__file__).resolve().parents[1] / "panel/index.html").read_text(
        encoding="utf-8"
    )
    assert "Personalidade onda 2" in html
    assert "balcão de atendimento" in html
