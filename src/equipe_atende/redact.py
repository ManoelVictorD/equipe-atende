"""Mascaramento de dados pessoais em logs (A11, LGPD B7).

Nenhum log da equipe-atende contém telefone, e-mail, CPF ou conteúdo
completo de mensagem de cliente. O que sai para o log é sempre a versão
mascarada; o conteúdo integral vive só na fila (SQLite local) e nunca em
stdout, arquivo de log ou trilha de auditoria exportada.
"""

from __future__ import annotations

import re

_EMAIL_RE = re.compile(r"([A-Za-z0-9._%+-]{1,2})[A-Za-z0-9._%+-]*@([A-Za-z0-9.-]+\.[A-Za-z]{2,})")
_PHONE_RE = re.compile(r"(\+?55[\s-]?)?(\(?\d{2}\)?[\s-]?)?(\d{4,5})[\s-]?(\d{4})")
_CPF_RE = re.compile(r"\b(\d{3})[.\s-]?\d{3}[.\s-]?\d{3}[.\s-]?\d{2}\b")
_CARD_RE = re.compile(r"\b(\d{4})[\s-]?\d{4}[\s-]?\d{4}[\s-]?(\d{4})\b")


def mask_pii(text: str) -> str:
    """Masca e-mail, telefone, CPF e número de cartão num texto qualquer."""
    if not text:
        return text
    out = _EMAIL_RE.sub(r"\1***@\2", text)
    out = _CPF_RE.sub(r"\1.***.***-**", out)
    out = _CARD_RE.sub(r"\1 **** **** \2", out)
    out = _PHONE_RE.sub(lambda m: _mask_phone(m), out)
    return out


def _mask_phone(match: re.Match[str]) -> str:
    tail = match.group(4) or ""
    prefix = (match.group(1) or "") + (match.group(2) or "")
    middle = match.group(3) or ""
    return f"{prefix}****-{tail}" if middle else match.group(0)


def mask_sender(sender: str) -> str:
    """Masca o identificador do remetente: mostra só o começo + '***'."""
    cleaned = (sender or "").strip()
    if not cleaned:
        return "desconhecido"
    if "@" in cleaned:
        return mask_pii(cleaned)
    if len(cleaned) <= 4:
        return cleaned[0] + "***"
    return cleaned[:4] + "***"


def preview(text: str, limit: int = 60) -> str:
    """Prévia mascarada e cortada de uma mensagem, para logs e painel."""
    masked = mask_pii((text or "").replace("\n", " ").strip())
    if len(masked) > limit:
        return masked[: limit - 3].rstrip() + "..."
    return masked
