"""Gera panel/demo-data.json a partir da caixa de demonstração.

Uso:
    python scripts/export_panel_data.py [--db PATH] [--out panel/demo-data.json]

Roda o pipeline completo (triagem + CrewAI em modo demonstração) sobre
as 8 mensagens fictícias e grava o JSON que o painel do GitHub Pages lê.
Determinístico: a mesma entrada sempre gera o mesmo arquivo.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

# Permite rodar a partir da raiz do repositório sem instalar o pacote.
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from equipe_atende.cli import cmd_export_panel  # noqa: E402


def main() -> int:
    parser = argparse.ArgumentParser(description="Exporta os dados do painel de demonstração.")
    parser.add_argument("--db", default="equipe-atende.db")
    parser.add_argument("--out", default="panel/demo-data.json")
    args = parser.parse_args()
    return cmd_export_panel(args)


if __name__ == "__main__":
    raise SystemExit(main())
