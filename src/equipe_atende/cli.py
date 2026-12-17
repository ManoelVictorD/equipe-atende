"""CLI da equipe-atende.

Comandos:
    equipe-atende demo [--db PATH]
        Processa as 8 mensagens de demonstração e mostra a fila.
    equipe-atende queue [--db PATH] [--status STATUS]
        Lista os itens da fila.
    equipe-atende approve ITEM_ID [--by NOME] [--db PATH]
        Aprova o rascunho (vai para ``approved``; ainda NÃO envia).
    equipe-atende edit ITEM_ID --text "novo texto" [--by NOME]
        Edita o rascunho; o item volta para aprovação.
    equipe-atende reject ITEM_ID [--by NOME] [--note NOTA]
        Rejeita o rascunho (nunca será enviado).
    equipe-atende send ITEM_ID [--db PATH]
        Envia a resposta APROVADA (dry-run por padrão — nada sai da máquina).
    equipe-atende audit ITEM_ID
        Mostra a trilha de auditoria do item.
    equipe-atende export-panel [--db PATH] [--out panel/demo-data.json]
        Gera os dados do painel de demonstração do GitHub Pages.

Nenhum comando envia mensagem sem aprovação humana prévia — a trava
está em ``queue.send`` e é testada explicitamente (``tests/test_lock.py``).
"""

from __future__ import annotations

import argparse
from typing import cast
import json
import sys
from pathlib import Path

from .config import load_settings
from .demo_data import DEMO_MESSAGES
from .models import Decision, ItemStatus
from .pipeline import process_inbox
from .queue import ApprovalQueue, DryRunSender
from .redact import mask_sender, preview


def _queue(db: str) -> ApprovalQueue:
    return ApprovalQueue(db)


def cmd_demo(args: argparse.Namespace) -> int:
    settings = load_settings()
    queue = _queue(args.db)
    items = process_inbox(queue, DEMO_MESSAGES, settings)
    mode = (
        "demonstração (sem chave de API — sem custo)"
        if settings.demo_mode
        else "real (LLM configurado)"
    )
    print(f"Modo: {mode}")
    print(f"Itens processados: {len(items)} | aguardando aprovação: {len(queue.pending())}")
    for item in items:
        triage = item.triage
        cat = triage.category.value if triage else "?"
        pri = triage.priority.value if triage else "?"
        sender = mask_sender(item.message.sender)
        prev = preview(item.message.text)
        print(f"- {item.id} [{cat}/{pri}] {item.status.value} — de {sender}: {prev}")
    queue.close()
    return 0


def cmd_queue(args: argparse.Namespace) -> int:
    queue = _queue(args.db)
    status = ItemStatus(args.status) if args.status else None
    items = queue.list_items(status)
    if not items:
        print("Fila vazia.")
    for item in items:
        sender = mask_sender(item.message.sender)
        prev = preview(item.message.text)
        print(f"{item.id} [{item.status.value}] {item.message.channel.value} de {sender}: {prev}")
    print(f"Total: {len(items)}")
    queue.close()
    return 0


def cmd_approve(args: argparse.Namespace) -> int:
    queue = _queue(args.db)
    try:
        item = queue.decide(args.item_id, Decision.APPROVE, args.by)
    except (KeyError, ValueError) as exc:
        print(f"Erro: {exc}", file=sys.stderr)
        queue.close()
        return 1
    print(
        f"{item.id} aprovado por {args.by}. Pronto para envio com `send` — nada foi enviado ainda."
    )
    queue.close()
    return 0


def cmd_edit(args: argparse.Namespace) -> int:
    queue = _queue(args.db)
    try:
        item = queue.decide(args.item_id, Decision.EDIT, args.by, edited_text=args.text)
    except (KeyError, ValueError) as exc:
        print(f"Erro: {exc}", file=sys.stderr)
        queue.close()
        return 1
    print(
        f"{item.id} editado por {args.by}. Voltou para aprovação — "
        "o texto editado também precisa ser aprovado."
    )
    queue.close()
    return 0


def cmd_reject(args: argparse.Namespace) -> int:
    queue = _queue(args.db)
    try:
        item = queue.decide(args.item_id, Decision.REJECT, args.by, note=args.note or "")
    except (KeyError, ValueError) as exc:
        print(f"Erro: {exc}", file=sys.stderr)
        queue.close()
        return 1
    print(f"{item.id} rejeitado por {args.by}. Este rascunho nunca será enviado.")
    queue.close()
    return 0


def cmd_send(args: argparse.Namespace) -> int:
    queue = _queue(args.db)
    try:
        receipt = queue.send(args.item_id, DryRunSender())
    except (KeyError, ValueError, RuntimeError) as exc:
        print(f"Envio bloqueado: {exc}", file=sys.stderr)
        queue.close()
        return 1
    print(f"Enviado (dry-run, nada saiu da máquina). Recibo: {receipt}")
    queue.close()
    return 0


def cmd_audit(args: argparse.Namespace) -> int:
    queue = _queue(args.db)
    try:
        events = queue.audit_trail(args.item_id)
    except KeyError as exc:
        print(f"Erro: {exc}", file=sys.stderr)
        queue.close()
        return 1
    for event in events:
        print(f"{event.seq:>3} {event.at.isoformat()} {event.event} {event.detail}")
    queue.close()
    return 0


def cmd_export_panel(args: argparse.Namespace) -> int:
    settings = load_settings()
    queue = _queue(args.db)
    items = process_inbox(queue, DEMO_MESSAGES, settings)
    data = {
        "business": settings.business_name,
        "mode": "demo",
        "generated_by": "equipe-atende demo (determinístico)",
        "items": [
            {
                "id": item.id,
                "channel": item.message.channel.value,
                "sender": mask_sender(item.message.sender),
                "text": item.message.text,
                "category": item.triage.category.value if item.triage else None,
                "priority": item.triage.priority.value if item.triage else None,
                "summary": item.triage.summary if item.triage else "",
                "needs_human": item.triage.needs_human if item.triage else False,
                "draft": item.draft.text if item.draft else "",
                "status": item.status.value,
            }
            for item in items
        ],
    }
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Painel exportado: {out} ({len(items)} itens)")
    queue.close()
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="equipe-atende",
        description=(
            "Equipe de agentes que tria mensagens e redige respostas — "
            "só envia com aprovação humana."
        ),
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p = sub.add_parser("demo", help="processa a caixa de demonstração")
    p.add_argument("--db", default="equipe-atende.db")
    p.set_defaults(func=cmd_demo)

    p = sub.add_parser("queue", help="lista a fila")
    p.add_argument("--db", default="equipe-atende.db")
    p.add_argument("--status", default=None, choices=[s.value for s in ItemStatus])
    p.set_defaults(func=cmd_queue)

    p = sub.add_parser("approve", help="aprova o rascunho (não envia)")
    p.add_argument("item_id")
    p.add_argument("--by", default="dono")
    p.add_argument("--db", default="equipe-atende.db")
    p.set_defaults(func=cmd_approve)

    p = sub.add_parser("edit", help="edita o rascunho (volta para aprovação)")
    p.add_argument("item_id")
    p.add_argument("--text", required=True)
    p.add_argument("--by", default="dono")
    p.add_argument("--db", default="equipe-atende.db")
    p.set_defaults(func=cmd_edit)

    p = sub.add_parser("reject", help="rejeita o rascunho (nunca envia)")
    p.add_argument("item_id")
    p.add_argument("--by", default="dono")
    p.add_argument("--note", default="")
    p.add_argument("--db", default="equipe-atende.db")
    p.set_defaults(func=cmd_reject)

    p = sub.add_parser("send", help="envia a resposta APROVADA (dry-run)")
    p.add_argument("item_id")
    p.add_argument("--db", default="equipe-atende.db")
    p.set_defaults(func=cmd_send)

    p = sub.add_parser("audit", help="mostra a trilha de auditoria do item")
    p.add_argument("item_id")
    p.add_argument("--db", default="equipe-atende.db")
    p.set_defaults(func=cmd_audit)

    p = sub.add_parser("export-panel", help="gera os dados do painel demo")
    p.add_argument("--db", default="equipe-atende.db")
    p.add_argument("--out", default="panel/demo-data.json")
    p.set_defaults(func=cmd_export_panel)

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    return cast(int, args.func(args))


if __name__ == "__main__":
    raise SystemExit(main())
