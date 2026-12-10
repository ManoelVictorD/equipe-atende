"""Modelos de dados da equipe-atende.

Toda mensagem que entra vira um ``QueueItem`` com uma máquina de estados
explícita. Nenhum estado pula a aprovação humana: o único caminho para
``sent`` passa por ``approved`` (ver ``queue.py``).

Estados:
    received -> triaged -> drafted -> awaiting_approval -> approved -> sent
    awaiting_approval -> edited -> awaiting_approval (nova revisão)
    awaiting_approval -> rejected (fim; nunca envia)
    qualquer estado -> failed (erro tratado, nunca crash — A10/A22)
"""

from __future__ import annotations

from datetime import datetime, UTC
from enum import Enum

from pydantic import BaseModel, Field, field_validator

MAX_MESSAGE_LEN = 4000
MAX_DRAFT_LEN = 2000
MAX_TEXT_FIELD = 500


class Channel(str, Enum):
    WHATSAPP = "whatsapp"
    INSTAGRAM = "instagram"
    EMAIL = "email"
    DEMO = "demo"


class Category(str, Enum):
    VENDA = "venda"
    SUPORTE = "suporte"
    RECLAMACAO = "reclamacao"
    ELOGIO = "elogio"
    DUVIDA = "duvida"
    SUSPEITO = "suspeito"  # golpe / spam / tentativa de injeção


class Priority(str, Enum):
    ALTA = "alta"
    MEDIA = "media"
    BAIXA = "baixa"


class ItemStatus(str, Enum):
    RECEIVED = "received"
    TRIAGED = "triaged"
    DRAFTED = "drafted"
    AWAITING_APPROVAL = "awaiting_approval"
    EDITED = "edited"
    APPROVED = "approved"
    SENT = "sent"
    REJECTED = "rejected"
    FAILED = "failed"


class Decision(str, Enum):
    APPROVE = "approve"
    EDIT = "edit"
    REJECT = "reject"


class IncomingMessage(BaseModel):
    """Uma mensagem de cliente, validada na entrada (A9)."""

    id: str = Field(..., min_length=1, max_length=100)
    channel: Channel
    sender: str = Field(..., min_length=1, max_length=MAX_TEXT_FIELD)
    text: str = Field(..., min_length=1, max_length=MAX_MESSAGE_LEN)
    received_at: datetime = Field(default_factory=lambda: datetime.now(UTC))

    @field_validator("text")
    @classmethod
    def _strip_text(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("text não pode ser vazio")
        return cleaned

    @field_validator("sender")
    @classmethod
    def _strip_sender(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("sender não pode ser vazio")
        return cleaned


class Triage(BaseModel):
    """Resultado da triagem: o que a mensagem é e o quanto urge."""

    category: Category
    priority: Priority
    summary: str = Field(..., max_length=MAX_TEXT_FIELD)
    needs_human: bool = False
    signals: list[str] = Field(default_factory=list)
    confidence: float = Field(default=0.0, ge=0.0, le=1.0)


class DraftReply(BaseModel):
    """Rascunho de resposta produzido pela equipe de agentes."""

    text: str = Field(..., min_length=1, max_length=MAX_DRAFT_LEN)
    tone: str = Field(default="cordial e direto", max_length=100)
    agent: str = Field(default="redator", max_length=100)
    reviewed: bool = False
    review_notes: str = Field(default="", max_length=MAX_TEXT_FIELD)


class ApprovalRecord(BaseModel):
    """Um registro imutável de decisão humana (trilha de auditoria, B6)."""

    item_id: str
    decision: Decision
    decided_by: str = Field(..., min_length=1, max_length=MAX_TEXT_FIELD)
    decided_at: datetime = Field(default_factory=lambda: datetime.now(UTC))
    note: str = Field(default="", max_length=MAX_TEXT_FIELD)
    edited_text: str | None = Field(default=None, max_length=MAX_DRAFT_LEN)


class QueueItem(BaseModel):
    """Um item da fila de atendimento, com estado e histórico."""

    id: str
    message: IncomingMessage
    status: ItemStatus = ItemStatus.RECEIVED
    triage: Triage | None = None
    draft: DraftReply | None = None
    approvals: list[ApprovalRecord] = Field(default_factory=list)
    idempotency_key: str
    send_receipt: str | None = None
    created_at: datetime = Field(default_factory=lambda: datetime.now(UTC))
    updated_at: datetime = Field(default_factory=lambda: datetime.now(UTC))


class AuditEvent(BaseModel):
    """Evento append-only da trilha de auditoria (nunca editado, B6)."""

    seq: int
    item_id: str
    event: str = Field(..., max_length=200)
    detail: str = Field(default="", max_length=MAX_TEXT_FIELD)
    at: datetime = Field(default_factory=lambda: datetime.now(UTC))
