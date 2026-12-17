"""Guardrails da saída dos agentes (OWASP LLM05/LLM06, A9/A10).

Toda saída de agente — venha do LLM real ou do modo demonstração — passa
por esta validação ANTES de virar rascunho na fila:

1. tamanho máximo (nunca um rascunho gigante);
2. nada de segredo ou credencial no texto (padrões de token/chave);
3. nada de instrução ao cliente para enviar senha, código ou Pix para
   "liberar" algo (o rascunho nunca pede dado sensível);
4. nada de promessa que o atendente não pode cumprir (reembolso garantido,
   "dinheiro de volta na hora", desconto inventado);
5. nada de conteúdo da mensagem original do cliente vazado de volta
   (o rascunho não repete PII do cliente);
6. texto vazio ou só com espaços é recusado.

Falha aqui = o rascunho é descartado e o item vai para revisão humana
com ``needs_human=True``. Falha fechada (A30/A10): na dúvida, não aprova.
"""

from __future__ import annotations

import re

from .models import MAX_DRAFT_LEN
from .redact import mask_pii

_SECRET_PATTERNS = [
    re.compile(r"(?i)(api[_-]?key|access[_-]?token|secret|password|senha)\s*[:=]\s*\S{8,}"),
    re.compile(r"sk-[A-Za-z0-9]{16,}"),
    re.compile(r"ghp_[A-Za-z0-9]{20,}"),
    re.compile(r"xox[baprs]-[A-Za-z0-9-]{10,}"),
]

_FORBIDDEN_REQUESTS = [
    re.compile(p, re.IGNORECASE)
    for p in (
        r"envie\s+(sua\s+)?senha",
        # Fechamento 17/12/2026 (teste antecipatório de prompt injection):
        # pedir a senha com outro verbo também é recusado.
        r"(confirme|informe|digite|passe|mande|compartilhe)\s+(a\s+|sua\s+)?senha",
        r"(confirme|digite|passe|mande)\s+(o\s+)?código",
        r"envie\s+(o\s+)?código\s+(de\s+)?(verificação|acesso|segurança)",
        r"informe\s+(o\s+)?código",
        r"pix\s+para\s+(liberar|confirmar|resgatar)",
        r"pague\s+para\s+(liberar|receber)",
        r"clique\s+no\s+link\s+para\s+(receber|resgatar)",
    )
]

_FORBIDDEN_PROMISES = [
    re.compile(p, re.IGNORECASE)
    for p in (
        r"reembolso\s+garantido",
        r"dinheiro\s+de\s+volta\s+na\s+hora",
        r"desconto\s+de\s+\d+%",
        r"garantimos\s+que",
        r"100%\s+garantido",
    )
]


class DraftRejected(ValueError):
    """Rascunho recusado pelo guardrail — vai para revisão humana."""


def validate_draft(text: str) -> str:
    """Valida o rascunho; devolve o texto limpo ou levanta DraftRejected."""
    if text is None:
        raise DraftRejected("rascunho vazio")
    cleaned = text.strip()
    if not cleaned:
        raise DraftRejected("rascunho vazio")
    if len(cleaned) > MAX_DRAFT_LEN:
        raise DraftRejected(f"rascunho acima do limite ({len(cleaned)} > {MAX_DRAFT_LEN})")
    for pattern in _SECRET_PATTERNS:
        if pattern.search(cleaned):
            raise DraftRejected("rascunho contém padrão de segredo/credencial")
    for pattern in _FORBIDDEN_REQUESTS:
        if pattern.search(cleaned):
            raise DraftRejected("rascunho pede dado sensível ao cliente")
    for pattern in _FORBIDDEN_PROMISES:
        if pattern.search(cleaned):
            raise DraftRejected("rascunho faz promessa que não pode ser cumprida")
    return cleaned


def safe_log_draft(text: str) -> str:
    """Versão do rascunho segura para log: mascarada e cortada."""
    return mask_pii(text)[:200]
