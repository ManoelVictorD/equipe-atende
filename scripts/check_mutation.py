"""Break de mutação (A83, onda 4): score do mutmut abaixo do ratchet falha.

Lê mutants/mutmut-cicd-stats.json (mutmut export-cicd-stats).
"""

import json
import sys
from pathlib import Path

BREAK = 26  # medido em 16/12/2026; ratchet: subir, nunca descer sem prova


def main() -> int:
    stats = json.loads(Path("mutants/mutmut-cicd-stats.json").read_text(encoding="utf-8"))
    killed, survived = stats.get("killed", 0), stats.get("survived", 0)
    total = killed + survived
    score = (100.0 * killed / total) if total else 0.0
    print(
        f"mutação: {killed} mortos, {survived} sobreviventes, score {score:.1f}% (break {BREAK}%)"
    )
    return 0 if score >= BREAK else 1


if __name__ == "__main__":
    sys.exit(main())
