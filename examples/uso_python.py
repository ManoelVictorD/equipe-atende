"""Exemplo de uso da equipe-atende como biblioteca.

Roda o pipeline completo sobre uma mensagem e mostra a trava de envio:
o envio sem aprovação é bloqueado; depois de aprovar, funciona.
"""

from equipe_atende import ApprovalQueue, DryRunSender, load_settings
from equipe_atende.models import Decision, IncomingMessage
from equipe_atende.pipeline import process_message
from equipe_atende.queue import NotApprovedError


def main() -> None:
    queue = ApprovalQueue(":memory:")
    settings = load_settings()  # sem chave => modo demonstração

    msg = IncomingMessage(
        id="ex-01",
        channel="whatsapp",
        sender="Ana",
        text="Quanto custa o bolo de chocolate de 2kg?",
    )
    item = process_message(queue, msg, settings)
    print("status:", item.status.value)
    print("categoria:", item.triage.category.value)
    print("rascunho:", item.draft.text)

    try:
        queue.send(item.id, DryRunSender())
    except NotApprovedError as exc:
        print("trava funcionando:", exc)

    queue.decide(item.id, Decision.APPROVE, "dono")
    receipt = queue.send(item.id, DryRunSender())
    print("enviado (dry-run):", receipt)
    queue.close()


if __name__ == "__main__":
    main()
