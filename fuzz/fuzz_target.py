"""Alvo de fuzzing A46: triagem e guardrails de mensagens de cliente.

A mensagem do cliente é entrada não confiável (OWASP LLM01/LLM06): a
triagem por regras roda antes de qualquer LLM. O alvo alimenta
`detect_prompt_injection`, `detect_scam`, `triage_message` (via
`IncomingMessage`), `validate_draft` e `mask_pii` com bytes arbitrários.

Exceções documentadas (únicas aceitas):
- pydantic.ValidationError: `IncomingMessage` fora do contrato (A9).
- DraftRejected (ValueError): rascunho recusado pelo guardrail.
Qualquer outra exceção é um crash e falha o fuzzing.
"""

import json
import os
import sys

import atheris

sys.path.insert(
    0,
    os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"),
)

from pydantic import ValidationError  # noqa: E402

from equipe_atende.guardrails import DraftRejected, validate_draft  # noqa: E402
from equipe_atende.models import IncomingMessage  # noqa: E402
from equipe_atende.redact import mask_pii  # noqa: E402
from equipe_atende.triage import (  # noqa: E402
    detect_prompt_injection,
    detect_scam,
    triage_message,
)


def TestOneInput(data: bytes) -> None:
    text = data.decode("utf-8", errors="replace")
    # Texto bruto: detectores + guardrail + mascaramento.
    detect_prompt_injection(text)
    detect_scam(text)
    try:
        validate_draft(text)
    except DraftRejected:
        pass
    mask_pii(text)
    # Mensagem estruturada: JSON -> modelo validado -> triagem.
    try:
        obj = json.loads(text)
    except ValueError:
        return
    if not isinstance(obj, dict):
        return
    try:
        msg = IncomingMessage.model_validate(obj)
    except ValidationError:
        return
    triage_message(msg)


def main() -> None:
    atheris.Setup(sys.argv, TestOneInput)
    atheris.Fuzz()


if __name__ == "__main__":
    main()
