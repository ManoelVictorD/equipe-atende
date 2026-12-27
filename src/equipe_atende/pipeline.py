"""Pipeline: mensagem -> triagem -> equipe CrewAI -> fila de aprovação.

O fluxo completo, sempre na mesma ordem, sem atalho:

1. ``enqueue`` — a mensagem entra na fila (``received``).
2. ``triage`` — triagem determinística por regras (``triaged``).
3. Se a mensagem é SUSPEITA: rascunho de contenção (humano responde),
   sem passar pelo LLM — o conteúdo suspeito nunca alimenta o modelo.
4. Senão: a equipe CrewAI redige e revisa o rascunho; o guardrail
   valida a saída. Se o guardrail recusar, cai no rascunho de contenção
   e o item vai para revisão humana (falha fechada).
5. O rascunho entra na fila como ``awaiting_approval``. NADA é enviado
   aqui — o envio só acontece depois da decisão humana (``queue.send``).
"""

from __future__ import annotations

from .config import Settings
from .crew import run_crew
from .guardrails import DraftRejected
from .limitacao_adaptativa import LimitacaoAdaptativaLlm
from .models import DraftReply, IncomingMessage, ItemStatus, QueueItem
from .queue import ApprovalQueue
from .triage import triage_message

HOLDING_DRAFT = (
    "Olá! Obrigado pelo contato.\n"
    "Um atendente humano vai analisar a sua mensagem e responder em breve "
    "pelos nossos canais oficiais."
)


_LIMITACAO_LLM = LimitacaoAdaptativaLlm()


def process_message(
    queue: ApprovalQueue,
    message: IncomingMessage,
    settings: Settings,
    limitacao: LimitacaoAdaptativaLlm | None = None,
) -> QueueItem:
    """Processa uma mensagem até a fila de aprovação. Nunca envia nada."""
    item = queue.enqueue(message)
    if item.status.value != "received":
        return item  # já processada antes (idempotência)
    triage = triage_message(message)
    item = queue.set_triage(item.id, triage)

    if triage.category.value == "suspeito":
        draft = DraftReply(
            text=HOLDING_DRAFT,
            tone="cordial e direto",
            agent="sistema (contenção)",
            reviewed=True,
            review_notes="Mensagem suspeita: sem rascunho automático; revisão humana obrigatória.",
        )
        return queue.set_draft(item.id, draft)

    # Limitacao adaptativa (A183, ESP-10): so no modo real, em que ha
    # provedor externo com cota. Recusa local nao chama a rede e cai no
    # rascunho de contencao, sem perder a mensagem.
    limitador = limitacao if limitacao is not None else _LIMITACAO_LLM
    usa_provedor = not settings.demo_mode and bool(settings.llm_api_key)
    if usa_provedor and not limitador.permitir_chamada():
        draft = DraftReply(
            text=HOLDING_DRAFT,
            tone="cordial e direto",
            agent="sistema (contencao)",
            reviewed=True,
            review_notes=(
                "Provedor de LLM sob recusa por sobrecarga: chamada "
                "recusada localmente pela limitacao adaptativa; "
                "revisao humana obrigatoria."
            ),
        )
        return queue.set_draft(item.id, draft)
    try:
        draft = run_crew(message, triage, settings)
        if usa_provedor:
            limitador.registrar_aceito()
    except (DraftRejected, Exception) as exc:  # noqa: BLE001, falha fechada
        if usa_provedor:
            limitador.registrar_recusado()
        draft = DraftReply(
            text=HOLDING_DRAFT,
            tone="cordial e direto",
            agent="sistema (contenção)",
            reviewed=True,
            review_notes=(
                f"Rascunho da equipe recusado/indisponível ({type(exc).__name__}); "
                "revisão humana obrigatória."
            ),
        )
    return queue.set_draft(item.id, draft)


def process_inbox(
    queue: ApprovalQueue, messages: list[IncomingMessage], settings: Settings
) -> list[QueueItem]:
    """Processa uma lista de mensagens, uma a uma, sem parar no erro."""
    processed: list[QueueItem] = []
    for message in messages:
        try:
            processed.append(process_message(queue, message, settings))
        except Exception as exc:  # noqa: BLE001 — A10: nunca quebrar por dado ruim
            item = queue.enqueue(message)
            try:
                queue.transition(item.id, ItemStatus.FAILED, f"erro: {type(exc).__name__}")
            except Exception:
                pass
            processed.append(queue.get(item.id))
    return processed
