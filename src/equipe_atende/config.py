"""Configuração por variáveis de ambiente — fail-closed (A8/A10).

- Sem chave de API -> modo demonstração (respostas determinísticas,
  sem custo, sem rede). Nunca quebra, nunca inventa que enviou algo.
- Chave presente -> modo real (CrewAI com LLM compatível com OpenAI).
- Nenhum segredo tem valor padrão; nenhum segredo vai para log (A11).
"""

from __future__ import annotations

import os
import re
from dataclasses import dataclass
from urllib.parse import urlparse

# Teto de custo/token por chamada ao LLM real (A59): saída curta de
# atendimento; o guardrail ainda limita o rascunho a MAX_DRAFT_LEN.
MAX_LLM_OUTPUT_TOKENS = 800
LLM_TIMEOUT_SECONDS = 60
_LOOPBACK_HOSTS = {"127.0.0.1", "localhost", "::1"}


def validate_llm_base_url(url: str | None) -> str | None:
    """Allowlist de base_url (A59/SSRF): https, ou http só em loopback
    (LLM local). Sem userinfo/fragmento; qualquer outra forma falha
    fechada antes de a chave sair para um destino arbitrário."""
    if url is None:
        return None
    parsed = urlparse(url)
    host = (parsed.hostname or "").lower()
    if parsed.username or parsed.password or parsed.fragment or not host:
        raise ValueError("EQUIPE_ATENDE_LLM_BASE_URL inválida (sem userinfo/fragmento)")
    if parsed.scheme == "https":
        return url
    if parsed.scheme == "http" and host in _LOOPBACK_HOSTS:
        return url
    raise ValueError("EQUIPE_ATENDE_LLM_BASE_URL exige https (http só em loopback)")


def validate_llm_model(model: str) -> str:
    if not model or len(model) > 200 or re.search(r"[\s\x00-\x1f]", model):
        raise ValueError("EQUIPE_ATENDE_LLM_MODEL inválido")
    return model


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
            llm_model=validate_llm_model(source.get("EQUIPE_ATENDE_LLM_MODEL", "gpt-4o-mini")),
            llm_base_url=validate_llm_base_url(source.get("EQUIPE_ATENDE_LLM_BASE_URL") or None),
            db_path=source.get("EQUIPE_ATENDE_DB", "equipe-atende.db"),
            business_name=source.get("EQUIPE_ATENDE_BUSINESS", "Minha Loja"),
            demo_mode=key is None,
        )


def load_settings(env: dict[str, str] | None = None) -> Settings:
    """Carrega a configuração. Nunca levanta por falta de chave: sem chave,
    o modo demonstração assume (fail-closed, sem custo)."""
    return Settings.from_env(env)
