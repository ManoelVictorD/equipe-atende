# Operação — equipe-atende

## Rotina diária do dono

1. Abrir a fila: `equipe-atende queue --status awaiting_approval`.
2. Ler cada rascunho proposto.
3. **Aprovar** (`approve`), **editar** (`edit`) ou **rejeitar** (`reject`).
4. Enviar os aprovados: `equipe-atende send <item>`.
5. Conferir a trilha: `equipe-atende audit <item>`.

Nada é enviado sem o passo 3. O passo 4, sem aprovação, é bloqueado.

## Envio real (WhatsApp / Instagram)

Hoje o envio é **dry-run por padrão**: o `DryRunSender` registra o envio
e devolve um recibo, sem tocar em nenhuma rede. É o padrão seguro.

Para envio real, o dono precisa:

1. **WhatsApp:** conta na WhatsApp Cloud API (oficial, Meta) — número
   dedicado, token em variável de ambiente. **Nunca** usar API não
   oficial (Baileys/Evolution) no número principal: há risco de
   banimento da conta.
2. **Instagram:** conta profissional conectada à Meta, token em variável
   de ambiente.
3. Implementar um `BaseSender` com o cliente oficial, mantendo a mesma
   interface (`send(message, text) -> receipt`) — a trava de aprovação
   não muda: o sender só é chamado com item aprovado.

Enquanto não houver conector oficial configurado, o projeto **não envia
nada para fora da máquina** — e isso é intencional.

## Chave do LLM

- Guardar em variável de ambiente: `EQUIPE_ATENDE_LLM_API_KEY`.
- Nunca em arquivo, nunca no código, nunca no log.
- Rotação: gerar uma chave nova no provedor, trocar a variável, apagar a
  antiga. Se vazar: revogar primeiro, depois remover de onde estiver.
- Sem a chave, o projeto funciona em modo demonstração (sem custo).

## Banco local

- O arquivo `equipe-atende.db` (SQLite) fica na máquina do dono e contém
  mensagens de clientes (dado pessoal).
- **Não** subir para o GitHub, **não** enviar por e-mail, **não** colocar
  em backup compartilhado. Está no `.gitignore`.
- Backup: copiar o arquivo para um local só do dono. Exclusão de dado de
  cliente (LGPD, art. 18): apagar o item do banco (`DELETE FROM items
  WHERE id = ?`) e registrar na trilha de auditoria.

## Quando algo dá errado

| Sintoma | O que fazer |
|---|---|
| Rascunho estranho ou vazio | O guardrail já trocou por contenção; revise e responda à mão. |
| Item travado em `failed` | Ver `equipe-atende audit <item>`; reprocessar a mensagem (nova tentativa cria o mesmo item por idempotência). |
| LLM fora do ar (modo real) | O pipeline cai para contenção sozinho; nada é enviado sem você. Quando voltar, rode `demo`/processe de novo. |
| Envio duplicado | Impossível por desenho (idempotência); se um recibo se repetir, conferir a trilha de auditoria. |
