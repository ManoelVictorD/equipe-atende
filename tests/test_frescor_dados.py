"""Frescor: N/A por superfície inexistente (onda 4, 16/12/2026).

O único JSON de dados é fuzz/corpus/seed1.json — fixture de fuzz, não
dado exibido nem base normativa. Sem dado com validade, não há frescor
a vencer; este teste trava a premissa: se surgir base de dados real,
ele falha e o mecanismo de frescor passa a ser obrigatório.
"""

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_sem_base_de_dados_exibida():
    assert not (ROOT / "data").exists(), "surgiu data/: aplicar frescor (marca + teto de idade)"
