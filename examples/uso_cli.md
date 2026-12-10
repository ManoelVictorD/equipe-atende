# Exemplos de uso — equipe-atende

## CLI

```bash
# 1. Ver a equipe trabalhando (modo demonstração, sem custo)
equipe-atende demo

# 2. Ver só o que aguarda aprovação
equipe-atende queue --status awaiting_approval

# 3. Aprovar um rascunho (ainda NÃO envia)
equipe-atende approve item-a1b2c3d4e5f6 --by dono

# 4. Enviar o aprovado (dry-run: nada sai da máquina)
equipe-atende send item-a1b2c3d4e5f6

# 5. Editar e mandar para nova aprovação
equipe-atende edit item-a1b2c3d4e5f6 --text "Olá! O bolo sai por R$ 89, com entrega sábado."

# 6. Rejeitar (nunca será enviado)
equipe-atende reject item-a1b2c3d4e5f6 --note "cliente pediu para não responder"

# 7. Trilha de auditoria do item
equipe-atende audit item-a1b2c3d4e5f6

# 8. Tentar enviar sem aprovar — bloqueado (a trava)
equipe-atende send item-aguardando-aprovacao
# => "Envio bloqueado: ... não 'approved'. Nenhuma mensagem sai sem aprovação humana."
```

## Python

```python
from equipe_atende import ApprovalQueue, DryRunSender, load_settings
from equipe_atende.models import Decision, IncomingMessage
from equipe_atende.pipeline import process_message

queue = ApprovalQueue("equipe-atende.db")
settings = load_settings()  # sem chave => modo demonstração

msg = IncomingMessage(
    id="ex-01",
    channel="whatsapp",
    sender="Ana",
    text="Quanto custa o bolo de chocolate de 2kg?",
)
item = process_message(queue, msg, settings)
print(item.status)        # awaiting_approval
print(item.draft.text)    # rascunho proposto pela equipe

# A decisão é sempre humana:
queue.decide(item.id, Decision.APPROVE, "dono")

# Só agora o envio é permitido (dry-run por padrão):
receipt = queue.send(item.id, DryRunSender())
print("enviado:", receipt)
```
