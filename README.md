# equipe-atende — sua equipe de atendimento não dorme no ponto

> O dono de pequena empresa se afoga em mensagens de clientes no
> WhatsApp e no Instagram — e responde tarde, ou perde a venda.
> **equipe-atende** é uma equipe de agentes (CrewAI) que tria cada
> mensagem, redige a resposta e **só envia com a sua aprovação**: você
> aprova com um toque. O robô nunca envia sozinho. Nunca.

![Python](https://img.shields.io/badge/python-3.12-blue) ![CrewAI](https://img.shields.io/badge/CrewAI-1.15-orange) ![Licença MIT](https://img.shields.io/badge/licen%C3%A7a-MIT-green)

**Painel de demonstração:** https://manoelvictord.github.io/equipe-atende/

## A dor (validada — 6 perguntas)

1. **Quem sofre?** O dono de pequena empresa que atende no WhatsApp/Instagram.
2. **O que ele usa hoje?** O próprio celular, respondendo na mão, mensagem por mensagem.
3. **O que dói?** Mensagem sem resposta por horas — e venda perdida para o concorrente que respondeu primeiro.
4. **Quanto vale resolver?** Cada venda recuperada paga o dia. O custo de responder tarde é invisível — e diário.
5. **Por que agora?** Agentes de IA viraram padrão em 2026 (MCP, CrewAI, LangGraph) — mas quase todo agente de atendimento envia sozinho. O diferencial aqui é o contrário: o humano sempre decide.
6. **O que ele pagaria?** Por não perder venda e por dormir sem a caixa de entrada gritando — não por "mais um chatbot".

## Como funciona

```
mensagem do cliente
      │
      ▼
  ┌─────────┐   triagem por regras (sem LLM, sem custo)
  │ TRIADOR │   categoria + prioridade + golpe/injeção
  └────┬────┘
       ▼
  ┌─────────┐   CrewAI — 3 agentes com papéis distintos
  │ REDATOR │   redige a resposta (pt-BR, tom cordial e direto)
  └────┬────┘
       ▼
  ┌─────────┐   revisa tom, promessas e segurança
  │ REVISOR │   devolve a versão final
  └────┬────┘
       ▼
  guardrail em código ──► rascunho recusado? → contenção + humano
       │
       ▼
  ┌──────────────────┐
  │ FILA DE APROVAÇÃO│   você aprova, edita ou rejeita — com um toque
  └──────┬───────────┘
         ▼
   aprovado ──► envio (dry-run por padrão; nunca 2×)
   rejeitado ──► nunca é enviado. Fim.
```

**A trava, em uma frase:** `queue.send()` só envia quando o item está
`approved` — qualquer outro estado é bloqueado, sem exceção, e o envio é
idempotente (o mesmo item nunca é enviado duas vezes). Testada em
`tests/test_queue_lock.py` (11 testes dedicados).

## Dois modos — e o padrão não custa nada

| Modo | Quando | Custo | Rede |
|---|---|---|---|
| **Demonstração** (padrão) | Sem `EQUIPE_ATENDE_LLM_API_KEY` | R$ 0 | Nenhuma — LLM determinístico local |
| **Real** | Com a chave | O do provedor | Só o texto + categoria vão ao LLM |

Sem chave, o projeto funciona completo: triagem, equipe, rascunhos e
painel — tudo determinístico, para testar sem gastar nada.

## Como rodar

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements-dev.txt

# Ver a equipe trabalhando na caixa de demonstração (8 mensagens)
equipe-atende demo

# Ver a fila
equipe-atende queue

# Aprovar um rascunho (ainda NÃO envia) e depois enviar (dry-run)
equipe-atende approve item-xxxxxxxxxxxx --by dono
equipe-atende send item-xxxxxxxxxxxx

# Editar (volta para aprovação) ou rejeitar (nunca envia)
equipe-atende edit item-xxxxxxxxxxxx --text "Novo texto da resposta."
equipe-atende reject item-xxxxxxxxxxxx --note "não é nosso cliente"

# Trilha de auditoria do item
equipe-atende audit item-xxxxxxxxxxxx

# Testes
python -m pytest -q
```

### Modo real (com LLM)

```bash
export EQUIPE_ATENDE_LLM_API_KEY="sua-chave"
export EQUIPE_ATENDE_LLM_MODEL="gpt-4o-mini"          # opcional
export EQUIPE_ATENDE_LLM_BASE_URL="https://..."       # opcional, provedor compatível com OpenAI
export EQUIPE_ATENDE_BUSINESS="Nome da sua loja"      # opcional
equipe-atende demo
```

A chave vive só em variável de ambiente — nunca no código, no log ou no
painel. Sem ela, o modo demonstração assume sozinho.

## O painel de aprovação (demonstração)

O painel em `panel/` é a demonstração visual da fila: cartões por
mensagem com canal, categoria, prioridade e o rascunho proposto — e os
botões **Aprovar**, **Editar** e **Rejeitar**. No ar no GitHub Pages:
https://manoelvictord.github.io/equipe-atende/

É uma demonstração: os dados são as 8 mensagens fictícias e as decisões
ficam no navegador de quem abre. O painel nunca envia nada.

## Segurança — o que está travado por desenho

- **Nunca envia sem aprovação humana** (a trava central, testada).
- **Prompt injection é dado, nunca instrução:** a triagem de segurança
  (golpe, injeção) roda em código antes de qualquer LLM; a mensagem do
  cliente é delimitada no prompt; mensagem suspeita nem alimenta o modelo.
- **Guardrail em código** valida toda saída de agente: nada de pedir
  senha/código/Pix, nada de segredo no texto, nada de promessa impossível.
- **Logs sem dado pessoal:** e-mail, telefone, CPF e cartão são mascarados.
- **Trilha de auditoria append-only:** cada transição e cada decisão fica
  registrada — quem decidiu, quando, o quê.
- **Sem segredo no código:** Gitleaks bloqueante no CI; secret scanning +
  push protection no repositório.
- **Dependências auditadas:** `pip-audit` bloqueante; Dependabot; CodeQL
  `security-extended`; actions fixadas por SHA + `actions.lock`.

Detalhes e mapeamento item a item da baseline: `THREAT-MODEL.md`.
- **Canary token (A49):** tripwire de detecção — https://canarytokens.com/feedback/terms/images/p48pp6n0zl1nu73yl1lec23x8/contact.php — se alguém acessar essa URL, um alerta vai para o e-mail de monitoramento do mantenedor.
Operação (envio real, rotação de chave, backup do banco local):
`docs/operacao.md`. Arquitetura e decisões: `docs/architecture.md`.

## Estrutura

```
equipe-atende/
├── src/equipe_atende/
│   ├── models.py      # modelos Pydantic + máquina de estados
│   ├── triage.py      # triagem determinística por regras (pt-BR)
│   ├── crew.py        # orquestração CrewAI: Triador → Redator → Revisor
│   ├── guardrails.py  # validação da saída dos agentes
│   ├── queue.py       # fila de aprovação + trava de envio + auditoria + DryRunSender
│   ├── redact.py      # mascaramento de PII em logs
│   ├── pipeline.py    # mensagem → triagem → equipe → fila
│   ├── demo_data.py   # caixa de demonstração (8 mensagens)
│   ├── config.py      # configuração por ambiente (fail-closed)
│   └── cli.py         # CLI
├── tests/             # pytest — triagem, trava, guardrails, pipeline, crew
├── panel/             # painel de aprovação (GitHub Pages, estático)
├── docs/              # arquitetura + operação
├── examples/          # exemplos de uso (CLI e Python)
└── scripts/           # export_panel_data.py, console_check.py
```

## Referências que sustentam o projeto

- [crewAIInc/crewAI](https://github.com/crewAIInc/crewAI) — orquestração
  multi-agente por papéis (o modelo de "equipe de agentes").
- [langchain-ai/langgraph](https://github.com/langchain-ai/langgraph) —
  orquestração de agentes com estado e human-in-the-loop.
- [andrewyng/openworker](https://github.com/andrewyng/openworker) — agente
  de desktop com aprovações e sandboxing (o modelo de agente seguro).
- [OWASP CheatSheetSeries](https://github.com/OWASP/CheatSheetSeries) —
  segurança de agentes, injeção de prompt em LLM e segurança de RAG/MCP.
- [mattpocock/skills](https://github.com/mattpocock/skills) — o formato de
  skill de agente.
- OWASP Top 10 for LLM (2026): agência excessiva (LLM06) subiu para o 3º
  lugar — é exatamente o risco que a trava de aprovação elimina.

## Roadmap

- [ ] Conector WhatsApp Cloud API (oficial) para envio real após aprovação.
- [ ] Conector Instagram (Meta) para envio real após aprovação.
- [ ] Painel local conectado ao banco real (além da demonstração estática).
- [ ] Métricas de tempo de resposta (antes/depois da equipe).
- [ ] Modelos de resposta por segmento (alimentação, beleza, serviços).
- [ ] RAG com as respostas aprovadas (o tom da empresa aprendido com ela).

## Nota sobre o runtime

O CI usa Python 3.12 no último patch (≥ 3.12.16, baseline A32). O runtime
local desta máquina é Python 3.12.3 (único disponível na VM) — nenhuma
funcionalidade depende de patch posterior; o pin `requires-python >= 3.12`
e o CI garantem a versão com o patch vigente onde o projeto roda de verdade.

## Licença

MIT — ver `LICENSE`.


Matriz de camadas de testes (baseline A65): [docs/MATRIZ-TESTES.md](docs/MATRIZ-TESTES.md).

## Como usar

```bash
python3 -m pip install -r requirements.txt  # quando houver
```

Testes: rode a suíte do repositório antes de qualquer mudança (comando no `package.json`/CI). Contribuição: veja `CONTRIBUTING.md`.
