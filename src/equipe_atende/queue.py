"""Fila de aprovação com máquina de estados e trilha de auditoria.

A TRAVA CENTRAL do projeto vive aqui:

- ``send()`` só envia quando o item está ``approved``. Qualquer outro
  estado levanta ``NotApprovedError`` — sem exceção, sem atalho, sem
  "enviar direto" (OWASP LLM06: agência excessiva é o risco nº 3 do
  Top 10 LLM 2026; aqui o agente NUNCA envia sozinho).
- Idempotência: cada item tem ``idempotency_key``; um segundo ``send()``
  do mesmo item é recusado (nunca envia 2× — A22).
- Transições inválidas são recusadas (ex.: aprovar um item rejeitado).
- A trilha de auditoria é append-only: eventos só são acrescentados,
  nunca editados nem apagados (B6).

Persistência: SQLite local (um arquivo), sem servidor. O dono roda na
própria máquina; nada sai dela sem ele aprovar.
"""

from __future__ import annotations

import hashlib
import os
import sqlite3
from datetime import datetime, UTC
from pathlib import Path

from .models import (
    ApprovalRecord,
    AuditEvent,
    Decision,
    DraftReply,
    IncomingMessage,
    ItemStatus,
    QueueItem,
    Triage,
)
from .redact import mask_sender, preview

# Transições permitidas: estado atual -> {estados de destino}.
_ALLOWED: dict[ItemStatus, set[ItemStatus]] = {
    ItemStatus.RECEIVED: {ItemStatus.TRIAGED, ItemStatus.FAILED},
    ItemStatus.TRIAGED: {ItemStatus.DRAFTED, ItemStatus.FAILED},
    ItemStatus.DRAFTED: {ItemStatus.AWAITING_APPROVAL, ItemStatus.FAILED},
    ItemStatus.AWAITING_APPROVAL: {
        ItemStatus.APPROVED,
        ItemStatus.EDITED,
        ItemStatus.REJECTED,
        ItemStatus.FAILED,
    },
    ItemStatus.EDITED: {ItemStatus.AWAITING_APPROVAL, ItemStatus.FAILED},
    ItemStatus.APPROVED: {ItemStatus.SENT, ItemStatus.FAILED},
    ItemStatus.SENT: set(),
    ItemStatus.REJECTED: set(),
    ItemStatus.FAILED: {ItemStatus.RECEIVED},
}


class NotApprovedError(RuntimeError):
    """Tentativa de envio sem aprovação humana — bloqueada por desenho."""


class InvalidTransitionError(ValueError):
    """Transição de estado não permitida pela máquina de estados."""


class AlreadySentError(RuntimeError):
    """O item já foi enviado — idempotência (nunca envia 2×)."""


def _now_iso() -> str:
    return datetime.now(UTC).isoformat()


def make_idempotency_key(message: IncomingMessage) -> str:
    raw = f"{message.channel}|{message.sender}|{message.text}|{message.received_at.isoformat()}"
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()[:32]


class ApprovalQueue:
    """Fila persistida em SQLite + trilha de auditoria append-only."""

    def __init__(self, db_path: str | Path = "equipe-atende.db") -> None:
        self.db_path = Path(db_path)
        # LGPD: a fila guarda mensagem e remetente de clientes; o arquivo
        # nasce 0600 (só o dono lê), nunca no umask do sistema.
        if not self.db_path.exists():
            fd = os.open(self.db_path, os.O_CREAT | os.O_WRONLY, 0o600)
            os.close(fd)
        else:
            os.chmod(self.db_path, 0o600)
        self._conn = sqlite3.connect(str(self.db_path), timeout=30.0)
        self._conn.execute("PRAGMA busy_timeout = 30000")
        self._conn.row_factory = sqlite3.Row
        self._init_schema()

    def _init_schema(self) -> None:
        self._conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS items (
                id TEXT PRIMARY KEY,
                data TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS audit (
                seq INTEGER PRIMARY KEY AUTOINCREMENT,
                item_id TEXT NOT NULL,
                event TEXT NOT NULL,
                detail TEXT NOT NULL,
                at TEXT NOT NULL
            );
            """
        )
        self._conn.commit()

    # -- auditoria ------------------------------------------------------
    def _audit(self, item_id: str, event: str, detail: str = "") -> None:
        self._conn.execute(
            "INSERT INTO audit (item_id, event, detail, at) VALUES (?, ?, ?, ?)",
            (item_id, event, detail, _now_iso()),
        )
        self._conn.commit()

    def audit_trail(self, item_id: str) -> list[AuditEvent]:
        rows = self._conn.execute(
            "SELECT seq, item_id, event, detail, at FROM audit WHERE item_id = ? ORDER BY seq",
            (item_id,),
        ).fetchall()
        return [
            AuditEvent(
                seq=r["seq"],
                item_id=r["item_id"],
                event=r["event"],
                detail=r["detail"],
                at=datetime.fromisoformat(r["at"]),
            )
            for r in rows
        ]

    # -- itens ----------------------------------------------------------
    def _save_no_commit(self, item: QueueItem) -> None:
        item.updated_at = datetime.now(UTC)
        self._conn.execute(
            "INSERT OR REPLACE INTO items (id, data) VALUES (?, ?)",
            (item.id, item.model_dump_json()),
        )

    def _save(self, item: QueueItem) -> None:
        self._save_no_commit(item)
        self._conn.commit()

    def _audit_no_commit(self, item_id: str, event: str, detail: str = "") -> None:
        self._conn.execute(
            "INSERT INTO audit (item_id, event, detail, at) VALUES (?, ?, ?, ?)",
            (item_id, event, detail, _now_iso()),
        )

    def _load(self, item_id: str) -> QueueItem:
        row = self._conn.execute("SELECT data FROM items WHERE id = ?", (item_id,)).fetchone()
        if row is None:
            raise KeyError(f"item inexistente: {item_id}")
        return QueueItem.model_validate_json(row["data"])

    def enqueue(self, message: IncomingMessage) -> QueueItem:
        key = make_idempotency_key(message)
        existing = self._conn.execute(
            "SELECT data FROM items WHERE json_extract(data, '$.idempotency_key') = ?",
            (key,),
        ).fetchone()
        if existing is not None:
            return QueueItem.model_validate_json(existing["data"])
        item = QueueItem(
            id=f"item-{key[:12]}",
            message=message,
            idempotency_key=key,
        )
        self._save(item)
        self._audit(
            item.id,
            "received",
            f"canal={message.channel.value} de={mask_sender(message.sender)} "
            f"msg={preview(message.text)}",
        )
        return item

    def transition(self, item_id: str, target: ItemStatus, detail: str = "") -> QueueItem:
        item = self._load(item_id)
        allowed = _ALLOWED.get(item.status, set())
        if target not in allowed:
            raise InvalidTransitionError(
                f"transição inválida: {item.status.value} -> {target.value}"
            )
        item.status = target
        self._save(item)
        self._audit(item.id, f"status:{target.value}", detail)
        return item

    def set_triage(self, item_id: str, triage: Triage) -> QueueItem:
        item = self._load(item_id)
        if item.status != ItemStatus.RECEIVED:
            raise InvalidTransitionError(
                f"triagem exige status received (atual: {item.status.value})"
            )
        item.triage = triage
        self._save(item)  # persiste antes da transição (que recarrega do banco)
        return self.transition(
            item_id,
            ItemStatus.TRIAGED,
            f"categoria={triage.category.value} prioridade={triage.priority.value}",
        )

    def set_draft(self, item_id: str, draft: DraftReply) -> QueueItem:
        item = self._load(item_id)
        if item.status != ItemStatus.TRIAGED:
            raise InvalidTransitionError(
                f"rascunho exige status triaged (atual: {item.status.value})"
            )
        item.draft = draft
        self._save(item)  # persiste antes da transição (que recarrega do banco)
        item = self.transition(item_id, ItemStatus.DRAFTED, "rascunho pronto")
        return self.transition(item.id, ItemStatus.AWAITING_APPROVAL, "aguardando aprovação humana")

    # -- decisões humanas ----------------------------------------------
    def decide(
        self,
        item_id: str,
        decision: Decision,
        decided_by: str,
        note: str = "",
        edited_text: str | None = None,
    ) -> QueueItem:
        item = self._load(item_id)
        if item.status != ItemStatus.AWAITING_APPROVAL:
            raise InvalidTransitionError(
                f"decisão exige status awaiting_approval (atual: {item.status.value})"
            )
        record = ApprovalRecord(
            item_id=item_id,
            decision=decision,
            decided_by=decided_by,
            note=note,
            edited_text=edited_text,
        )
        item.approvals.append(record)
        if decision is Decision.APPROVE:
            self._save(item)  # persiste o registro antes da transição
            item = self.transition(item_id, ItemStatus.APPROVED, f"aprovado por {decided_by}")
        elif decision is Decision.REJECT:
            self._save(item)  # persiste o registro antes da transição
            item = self.transition(
                item_id, ItemStatus.REJECTED, f"rejeitado por {decided_by}: {note}"
            )
        else:  # EDIT
            if not edited_text or not edited_text.strip():
                raise ValueError("edição exige edited_text não vazio")
            if item.draft is not None:
                item.draft = DraftReply(
                    text=edited_text.strip(),
                    tone=item.draft.tone,
                    agent=item.draft.agent,
                    reviewed=True,
                    review_notes="editado pelo dono",
                )
            self._save(item)  # persiste edição + registro antes das transições
            item = self.transition(item_id, ItemStatus.EDITED, f"editado por {decided_by}")
            item = self.transition(
                item.id, ItemStatus.AWAITING_APPROVAL, "nova revisão aguardando aprovação"
            )
        return item

    # -- envio: A TRAVA -------------------------------------------------
    def send(self, item_id: str, sender: BaseSender) -> str:
        """Envia a resposta APROVADA. Sem aprovação, bloqueia (fail-closed).

        Atomicidade entre processos (catálogo 31, CWE-362): leitura,
        checagem de aprovação/recibo, envio e gravação do recibo acontecem
        sob BEGIN IMMEDIATE — dois CLIs simultâneos não passam os dois pela
        checagem; o segundo espera (busy_timeout) e encontra o recibo.
        """
        self._conn.execute("BEGIN IMMEDIATE")
        try:
            item = self._load(item_id)
            if item.send_receipt is not None:
                raise AlreadySentError(f"item {item_id} já enviado (recibo {item.send_receipt})")
            if item.status != ItemStatus.APPROVED:
                raise NotApprovedError(
                    f"envio bloqueado: item {item_id} está em "
                    f"'{item.status.value}', não 'approved'. "
                    "Nenhuma mensagem sai sem aprovação humana."
                )
            if item.draft is None:
                raise NotApprovedError(f"envio bloqueado: item {item_id} não tem rascunho aprovado")
            receipt = sender.send(item.message, item.draft.text)
            item.send_receipt = receipt
            item.status = ItemStatus.SENT
            self._save_no_commit(item)
            self._audit_no_commit(item_id, "status:sent", f"enviado recibo={receipt}")
            self._conn.commit()
            return receipt
        except BaseException:
            self._conn.rollback()
            raise

    # -- consultas ------------------------------------------------------
    def get(self, item_id: str) -> QueueItem:
        return self._load(item_id)

    def list_items(self, status: ItemStatus | None = None) -> list[QueueItem]:
        rows = self._conn.execute("SELECT data FROM items ORDER BY data").fetchall()
        items = [QueueItem.model_validate_json(r["data"]) for r in rows]
        if status is not None:
            items = [i for i in items if i.status == status]
        return items

    def pending(self) -> list[QueueItem]:
        return self.list_items(ItemStatus.AWAITING_APPROVAL)

    def stats(self) -> dict[str, int]:
        out: dict[str, int] = {s.value: 0 for s in ItemStatus}
        for item in self.list_items():
            out[item.status.value] += 1
        out["total"] = sum(out.values())
        return out

    def close(self) -> None:
        self._conn.close()


class BaseSender:
    """Interface de envio. Só é chamada com item aprovado (ver send())."""

    def send(self, message: IncomingMessage, text: str) -> str:
        raise NotImplementedError


class DryRunSender(BaseSender):
    """Registra o envio sem tocar em nenhuma rede — o padrão seguro.

    O envio real (WhatsApp/Instagram) exige configuração explícita do
    dono (ver ``docs/operacao.md``) e NUNCA acontece no modo demonstração.
    """

    def __init__(self) -> None:
        self.sent: list[dict[str, str]] = []

    def send(self, message: IncomingMessage, text: str) -> str:
        receipt = f"dryrun-{len(self.sent) + 1:04d}-{message.id}"
        self.sent.append(
            {
                "receipt": receipt,
                "channel": message.channel.value,
                "to": mask_sender(message.sender),
                "text": preview(text, 120),
            }
        )
        return receipt
