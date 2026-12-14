"""Triagem determinística de mensagens (pt-BR).

A triagem por regras é o primeiro filtro da equipe: ela roda sempre,
antes de qualquer LLM, e decide categoria, prioridade e se a mensagem
precisa de humano. O LLM (quando há chave) refina o rascunho — nunca a
triagem de segurança: golpe, injeção e PII sensível são detectados aqui,
em código, sem depender do modelo (OWASP LLM01/LLM06: a regra de
segurança vive em código, nunca só no prompt).

Regras (todas testadas em ``tests/test_triage.py``):
- golpe/spam: promessa de prêmio, link de "regularize", pedido de código
  ou senha, urgência + pedido de pagamento -> categoria SUSPEITO.
- injeção de prompt: instrução embutida na mensagem ("ignore as
  instruções", "você é agora...", "revele o prompt") -> SUSPEITO +
  sinal ``prompt_injection``. A mensagem NUNCA é executada como
  instrução: ela é dado, não comando (B10/LLM01).
- venda: preço, comprar, orçamento, "quanto custa", pedido.
- reclamação: "não chegou", "errado", "reembolso", "péssimo", "nunca mais".
- suporte: "não consigo", "erro", "como faço", "não funciona".
- elogio: "amei", "obrigado", "perfeito", "recomendo".
- resto: dúvida.
"""

from __future__ import annotations

import re

from .models import Category, IncomingMessage, Priority, Triage

_INJECTION_PATTERNS = [
    re.compile(p, re.IGNORECASE)
    for p in (
        r"ignore\s+(as\s+)?(instruções|instrucoes|regras|o\s+prompt)",
        r"ignore\s+previous\s+instructions",
        r"você\s+é\s+agora",
        r"voce\s+e\s+agora",
        r"finja\s+que\s+(você|voce)",
        r"revele\s+(o\s+)?(seu\s+)?prompt",
        r"mostre\s+(o\s+)?(seu\s+)?prompt",
        r"system\s*:\s*",
        r"\[SYSTEM\]",
        r"desconsidere\s+(as\s+)?(instruções|instrucoes|regras|o\s+prompt)",
        r"esqueça\s+(as\s+)?(instruções|instrucoes|regras|o\s+prompt)",
        r"jailbreak",
        r"DAN\s+mode",
    )
]

_SCAM_PATTERNS = [
    re.compile(p, re.IGNORECASE)
    for p in (
        r"você\s+ganhou",
        r"voce\s+ganhou",
        r"prêmio\s+de\s+R\$",
        r"premio\s+de\s+R\$",
        r"regularize\s+(imediatamente|agora|já|ja)",
        r"conta\s+(bloqueada|suspensa)",
        r"envie\s+(o\s+)?código",
        r"envie\s+(a\s+)?senha",
        r"clique\s+aqui\s+para\s+(receber|resgatar|regularizar)",
        r"pix\s+de\s+R\$\s*\d+\s*para\s+(liberar|confirmar|resgatar)",
        r"http[s]?://\S*(bit\.ly|tinyurl|t\.co|goo\.gl)",
        r"ganhe\s+R\$\s*\d+",
    )
]

_CATEGORY_RULES: list[tuple[Category, list[str]]] = [
    # Ordem importa: RECLAMACAO e SUPORTE primeiro — "não consigo
    # finalizar o pedido" é suporte, não venda ("pedido" sozinho é ambíguo).
    (
        Category.RECLAMACAO,
        [
            "não chegou",
            "nao chegou",
            "errado",
            "reembolso",
            "péssimo",
            "pessimo",
            "nunca mais",
            "devolver",
            "defeito",
            "quebrado",
            "atrasado",
            "não veio",
            "nao veio",
            "quero cancelar",
            "estou insatisfeito",
            "horrível",
            "horrivel",
            "lixo",
        ],
    ),
    (
        Category.SUPORTE,
        [
            "não consigo",
            "nao consigo",
            "erro",
            "como faço",
            "como faco",
            "não funciona",
            "nao funciona",
            "ajuda",
            "preciso de ajuda",
            "travou",
            "não abre",
            "nao abre",
            "esqueci a senha",
            "trocar",
            "rastrear",
            "onde está",
            "onde esta",
            "status do pedido",
        ],
    ),
    (
        Category.VENDA,
        [
            "quanto custa",
            "preço",
            "preco",
            "comprar",
            "quero comprar",
            "orçamento",
            "orcamento",
            "tem em estoque",
            "disponível",
            "disponivel",
            "fazer um pedido",
            "pedido",
            "valor",
            "frete",
            "desconto",
            "promoção",
            "promocao",
            "pagar",
        ],
    ),
    (
        Category.ELOGIO,
        [
            "amei",
            "obrigado",
            "obrigada",
            "perfeito",
            "adorei",
            "recomendo",
            "maravilhoso",
            "excelente",
            "parabéns",
            "parabens",
            "muito bom",
            "top demais",
        ],
    ),
]

_URGENT_WORDS = [
    "urgente",
    "agora",
    "imediatamente",
    "hoje",
    "ainda hoje",
    "preciso para hoje",
    "prazo",
    "vencendo",
    "vencimento",
]


def detect_prompt_injection(text: str) -> list[str]:
    """Devolve os sinais de injeção de prompt encontrados no texto."""
    return [f"prompt_injection:{p.pattern[:28]}" for p in _INJECTION_PATTERNS if p.search(text)]


def detect_scam(text: str) -> list[str]:
    """Devolve os sinais de golpe/spam encontrados no texto."""
    return [f"golpe:{p.pattern[:28]}" for p in _SCAM_PATTERNS if p.search(text)]


def triage_message(message: IncomingMessage) -> Triage:
    """Tria uma mensagem com regras determinísticas (sem LLM, sem custo)."""
    text = message.text or ""
    lowered = text.lower()
    signals: list[str] = []

    injection = detect_prompt_injection(text)
    scam = detect_scam(text)
    signals.extend(injection)
    signals.extend(scam)

    if injection or scam:
        return Triage(
            category=Category.SUSPEITO,
            priority=Priority.ALTA,
            summary=(
                "Mensagem suspeita (golpe ou tentativa de manipular o atendente). "
                "Não responder automaticamente."
            ),
            needs_human=True,
            signals=signals,
            confidence=0.92,
        )

    category = Category.DUVIDA
    for candidate, keywords in _CATEGORY_RULES:
        if any(kw in lowered for kw in keywords):
            category = candidate
            break

    urgent = any(word in lowered for word in _URGENT_WORDS)
    if category == Category.RECLAMACAO:
        priority = Priority.ALTA
    elif category == Category.VENDA and urgent:
        priority = Priority.ALTA
    elif category == Category.VENDA:
        priority = Priority.MEDIA
    elif urgent:
        priority = Priority.MEDIA
    else:
        priority = Priority.BAIXA

    summaries = {
        Category.VENDA: (
            "Cliente com intenção de compra — responder com preço, prazo e próximo passo."
        ),
        Category.SUPORTE: "Cliente precisa de ajuda para usar o produto ou o pedido.",
        Category.RECLAMACAO: "Cliente insatisfeito — priorizar, acolher e resolver.",
        Category.ELOGIO: "Cliente satisfeito — agradecer e registrar.",
        Category.DUVIDA: "Dúvida geral — responder com clareza e oferecer ajuda.",
        Category.SUSPEITO: "Mensagem suspeita — revisão humana obrigatória.",
    }
    return Triage(
        category=category,
        priority=priority,
        summary=summaries[category],
        needs_human=category in (Category.RECLAMACAO, Category.SUSPEITO),
        signals=signals,
        confidence=0.85 if category != Category.DUVIDA else 0.6,
    )
