"""Regressão CLS (AUD-04, 21/12/2026): CLS local 0,234/0,307/0,063 porque
a lista nascia vazia e o rodapé saltava quando os cartões chegavam do
fetch. Correção: reserva de altura da lista em carregamento e KPIs/trilha
pré-renderizados no HTML."""

from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent


def test_cls_reserva_lista_carregando():
    css = (RAIZ / "panel/styles.css").read_text(encoding="utf-8")
    assert '.lista:has(> .vazio[role="status"])' in css
    assert "min-height: 100dvh" in css
    assert "scrollbar-gutter: stable" in css


def test_cls_kpis_pre_renderizados():
    html = (RAIZ / "panel/index.html").read_text(encoding="utf-8")
    assert 'id="kpi-fila">8<' in html
    assert 'id="kpi-suspeitas">2<' in html
    assert "Nenhuma decisão ainda" in html
