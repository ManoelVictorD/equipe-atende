# Política de Segurança — equipe-atende

## Como reportar uma vulnerabilidade

Envie um e-mail para **victorduarterabelo@gmail.com** com o assunto
`[SECURITY] equipe-atende` e a descrição do problema, incluindo passos para
reproduzir. **Não abra issue pública** com detalhes da vulnerabilidade.

Prazo de resposta: até **7 dias** para o primeiro retorno; correção de item
crítico em até **24 h** após a confirmação.

## O que este projeto faz com dados

- **Mensagens de clientes são dado pessoal.** Elas ficam num banco SQLite
  local (`equipe-atende.db`), na máquina de quem roda o projeto. Nada é
  enviado a nenhum servidor sem aprovação humana — nem a mensagem, nem o
  rascunho, nem a decisão.
- **Modo demonstração (padrão, sem chave de API):** nenhuma rede, nenhum
  custo, nenhuma chamada externa. A equipe CrewAI roda com um LLM
  determinístico local.
- **Modo real (com `EQUIPE_ATENDE_LLM_API_KEY`):** só o texto da mensagem e
  a categoria vão ao provedor de LLM configurado, para redigir o rascunho.
  A chave vive só em variável de ambiente — nunca no código, no log ou no
  painel. Sem a chave, o projeto funciona em modo demonstração.
- **Logs sem dado sensível:** e-mail, telefone, CPF e cartão são mascarados
  antes de qualquer log (`src/equipe_atende/redact.py`).
- **Painel do GitHub Pages:** só a caixa de demonstração (mensagens
  fictícias). As decisões de demonstração ficam no `localStorage` do
  navegador de quem abre — nada sai da máquina.

## A trava central

**Nenhuma mensagem é enviada sem aprovação humana.** O envio só acontece
em `ApprovalQueue.send`, que exige status `approved`, e é idempotente
(nunca envia duas vezes). O agente não tem ferramenta de envio. Ver
`tests/test_queue_lock.py` — 11 testes dedicados à trava.

## Controles aplicados (baseline de segurança)

- CI bloqueante: Gitleaks (histórico completo), `pip-audit` (dependências),
  CodeQL `security-extended` com envio de SARIF, dependency review em PRs.
- Actions fixadas por SHA + `actions.lock` (verificado no CI).
- Dependabot alerts + security updates, secret scanning + push protection
  habilitados no repositório.
- Triagem de segurança por regras antes de qualquer LLM; prompt injection
  tratado como dado, nunca como instrução; guardrail em código valida
  toda saída de agente antes de virar rascunho.
- Painel estático: sem recurso externo, CSP via `<meta>`, console do
  navegador silencioso (zero mensagens, verificado por leitura real).

## Escopo

Não há login, servidor próprio, pagamento ou upload. O banco é local e o
envio real (WhatsApp/Instagram) é feito só pelo dono, após aprovação, com
o `DryRunSender` como padrão seguro — ver `docs/operacao.md`.
