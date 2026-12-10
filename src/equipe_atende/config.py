"""Configuração por variáveis de ambiente — fail-closed (A8/A10).

- Sem chave de API -> modo demonstração (respostas determinísticas,
  sem custo, sem rede). Nunca quebra, nunca inventa que enviou algo.
- Chave presente -> modo real (CrewAI com LLM compatível com OpenAI).
- Nenhum segredo tem valor padrão; nenhum segredo vai para log (A11).
"""

from __future__ import annotations

import os
from dataclasses import dataclass


@dataclass(frozen=True)
class Settings:
    llm_api_key: str | None
    llm_model: str
    llm_base_url: str | None
    db_path: str
    business_name: str
    demo_mode: bool

    @classmethod
    def from_env(cls, env: dict[str, str] | None = None) -> Settings:
        source = os.environ if env is None else env
        key = source.get("EQUIPE_ATENDE_LLM_API_KEY") or None
        return cls(
            llm_api_key=key,
            llm_model=source.get("EQUIPE_ATENDE_LLM_MODEL", "gpt-4o-mini"),
            llm_base_url=source.get("EQUIPE_ATENDE_LLM_BASE_URL") or None,
            db_path=source.get("EQUIPE_ATENDE_DB", "equipe-atende.db"),
            business_name=source.get("EQUIPE_ATENDE_BUSINESS", "Minha Loja"),
            demo_mode=key is None,
        )


def load_settings(env: dict[str, str] | None = None) -> Settings:
    """Carrega a configuração. Nunca levanta por falta de chave: sem chave,
    o modo demonstração assume (fail-closed, sem custo)."""
    return Settings.from_env(env)
