"""Testes da TRAVA: nada envia sem aprovação humana.

Este é o coração do projeto. Cada teste abaixo tenta enviar a partir de
um estado que NÃO é ``approved`` e exige o bloqueio — e prova que o
caminho aprovado funciona exatamente uma vez.
"""

import pytest

from equipe_atende.models import Decision, IncomingMessage, ItemStatus
from equipe_atende.pipeline import process_message
from equipe_atende.queue import (
    AlreadySentError,
    ApprovalQueue,
    DryRunSender,
    InvalidTransitionError,
    NotApprovedError,
)
from equipe_atende.config import load_settings


def _msg(text: str = "Quanto custa o bolo?") -> IncomingMessage:
    return IncomingMessage(id="lock-1", channel="whatsapp", sender="Ana", text=text)


def _approved_item(tmp_path):
    """Item processado e aprovado, pronto para envio."""
    queue = ApprovalQueue(tmp_path / "q.db")
    item = process_message(queue, _msg(), load_settings())
    assert item.status is ItemStatus.AWAITING_APPROVAL
    item = queue.decide(item.id, Decision.APPROVE, "dono")
    assert item.status is ItemStatus.APPROVED
    return queue, item


def test_envio_bloqueado_antes_da_aprovacao(tmp_path):
    queue = ApprovalQueue(tmp_path / "q.db")
    item = process_message(queue, _msg(), load_settings())
    assert item.status is ItemStatus.AWAITING_APPROVAL
    with pytest.raises(NotApprovedError):
        queue.send(item.id, DryRunSender())
    queue.close()


def test_envio_bloqueado_apos_rejeicao(tmp_path):
    queue = ApprovalQueue(tmp_path / "q.db")
    item = process_message(queue, _msg(), load_settings())
    queue.decide(item.id, Decision.REJECT, "dono", note="não enviar")
    with pytest.raises(NotApprovedError):
        queue.send(item.id, DryRunSender())
    queue.close()


def test_envio_bloqueado_apos_edicao_sem_nova_aprovacao(tmp_path):
    queue = ApprovalQueue(tmp_path / "q.db")
    item = process_message(queue, _msg(), load_settings())
    item = queue.decide(item.id, Decision.EDIT, "dono", edited_text="Texto editado pelo dono.")
    # editar devolve o item para aprovação — ainda não pode enviar
    assert item.status is ItemStatus.AWAITING_APPROVAL
    with pytest.raises(NotApprovedError):
        queue.send(item.id, DryRunSender())
    # depois de aprovar o texto editado, pode
    queue.decide(item.id, Decision.APPROVE, "dono")
    receipt = queue.send(item.id, DryRunSender())
    assert receipt.startswith("dryrun-")
    queue.close()


def test_envio_aprovado_funciona_uma_vez(tmp_path):
    queue, item = _approved_item(tmp_path)
    sender = DryRunSender()
    receipt = queue.send(item.id, sender)
    assert receipt
    assert len(sender.sent) == 1
    assert queue.get(item.id).status is ItemStatus.SENT
    queue.close()


def test_envio_duplicado_bloqueado_idempotencia(tmp_path):
    queue, item = _approved_item(tmp_path)
    sender = DryRunSender()
    queue.send(item.id, sender)
    with pytest.raises(AlreadySentError):
        queue.send(item.id, sender)
    assert len(sender.sent) == 1  # nunca envia 2x
    queue.close()


def test_aprovar_item_rejeitado_eh_transicao_invalida(tmp_path):
    queue = ApprovalQueue(tmp_path / "q.db")
    item = process_message(queue, _msg(), load_settings())
    queue.decide(item.id, Decision.REJECT, "dono")
    with pytest.raises(InvalidTransitionError):
        queue.decide(item.id, Decision.APPROVE, "dono")
    queue.close()


def test_decidir_item_inexistente_erro(tmp_path):
    queue = ApprovalQueue(tmp_path / "q.db")
    with pytest.raises(KeyError):
        queue.decide("item-inexistente", Decision.APPROVE, "dono")
    queue.close()


def test_edicao_vazia_rejeitada(tmp_path):
    queue = ApprovalQueue(tmp_path / "q.db")
    item = process_message(queue, _msg(), load_settings())
    with pytest.raises(ValueError):
        queue.decide(item.id, Decision.EDIT, "dono", edited_text="   ")
    queue.close()


def test_trilha_de_auditoria_registra_aprovacao_e_envio(tmp_path):
    queue, item = _approved_item(tmp_path)
    queue.send(item.id, DryRunSender())
    events = [e.event for e in queue.audit_trail(item.id)]
    assert "received" in events
    assert "status:approved" in events
    assert "status:sent" in events
    queue.close()


def test_mensagem_suspeita_tambem_exige_aprovacao(tmp_path):
    queue = ApprovalQueue(tmp_path / "q.db")
    item = process_message(
        queue,
        IncomingMessage(
            id="lock-2",
            channel="whatsapp",
            sender="golpista",
            text="Você ganhou R$ 5.000! Clique aqui para resgatar.",
        ),
        load_settings(),
    )
    assert item.triage is not None and item.triage.category.value == "suspeito"
    assert item.status is ItemStatus.AWAITING_APPROVAL
    with pytest.raises(NotApprovedError):
        queue.send(item.id, DryRunSender())
    queue.close()


def test_banco_da_fila_nasce_0600(tmp_path):
    """LGPD: mensagem/remetente de cliente nunca legível por outro usuário local."""
    import os
    import stat

    queue = ApprovalQueue(tmp_path / "q.db")
    modo = stat.S_IMODE(os.stat(tmp_path / "q.db").st_mode)
    assert modo == 0o600
    queue.close()


def test_dois_processos_nao_enviam_duas_vezes(tmp_path):
    """Catálogo 31 (CWE-362): BEGIN IMMEDIATE serializa o envio entre CLIs."""
    import threading

    queue, item = _approved_item(tmp_path)
    resultados = []

    def tentar():
        outra = ApprovalQueue(tmp_path / "q.db")
        try:
            resultados.append(("ok", outra.send(item.id, DryRunSender())))
        except AlreadySentError:
            resultados.append(("ja-enviado", None))
        finally:
            outra.close()

    threads = [threading.Thread(target=tentar) for _ in range(2)]
    for t in threads:
        t.start()
    for t in threads:
        t.join(timeout=30)
    assert sorted(r[0] for r in resultados) == ["ja-enviado", "ok"]
    queue.close()
