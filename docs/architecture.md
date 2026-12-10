# Arquitetura — equipe-atende

## Decisões (ADRs)

### 1. CrewAI real, com LLM determinístico no modo demonstração

**Contexto:** a equipe precisa ser orquestração de agentes de verdade
(papéis distintos, tarefas sequenciais), mas o dono precisa testar sem
chave de API e sem custo.

**Decisão:** usar o CrewAI (`crewai==1.15.51`) com três agentes
(Triador, Redator, Revisor) e três tarefas sequenciais. O LLM é
abstraído por `build_llm()`: sem chave, um `BaseLLM` determinístico
(`DemoLLM`) responde por modelos de categoria; com chave, um
`crewai.LLM` real. O fluxo de agentes é idêntico nos dois modos —
só a fonte das palavras muda.

**Consequência:** os testes e o painel rodam sem rede e sem custo, e o
modo real não muda nenhuma linha de orquestração.

### 2. A trava de envio vive na fila, não no agente

**Contexto:** OWASP LLM06 (agência excessiva) é o 3º risco do Top 10
LLM 2026. Um agente com ferramenta de envio é um envio sem humano.

**Decisão:** o agente não tem ferramenta de envio — ele só produz texto.
O único caminho de envio é `ApprovalQueue.send()`, que exige status
`approved` e é idempotente. A trava é testada explicitamente
(`tests/test_queue_lock.py`).

**Consequência:** mesmo que o LLM seja manipulado por prompt injection,
o pior que acontece é um rascunho ruim — que o humano rejeita.

### 3. Triagem de segurança por regras, antes de qualquer LLM

**Contexto:** golpe e injeção de prompt não podem depender do modelo —
o modelo é justamente o que o atacante tenta manipular.

**Decisão:** `triage.py` roda antes do CrewAI, em código determinístico:
padrões de golpe (prêmio, link encurtado, pedido de código/senha) e de
injeção (pt-BR e inglês). Mensagem suspeita não alimenta o LLM: recebe
rascunho de contenção e vai para revisão humana.

### 4. Guardrail em código, não em prompt

**Contexto:** regra de segurança em prompt vaza e é burlada (LLM07).

**Decisão:** `guardrails.validate_draft()` valida toda saída em código
(segredo, pedido de dado sensível, promessa impossível, tamanho). Falha
fechada: rascunho recusado vira contenção + humano.

### 5. SQLite local, sem servidor

**Contexto:** o dono é uma pequena empresa; o projeto não pode exigir
nuvem, conta ou servidor para funcionar.

**Decisão:** fila + auditoria em SQLite local, um arquivo. O painel do
GitHub Pages é só demonstração estática (dados fictícios) e não toca no
banco real.

### 6. Painel estático de arquivo único

**Contexto:** o painel precisa abrir no GitHub Pages e ter console
totalmente silencioso (regra 24/A39).

**Decisão:** `panel/index.html` é um arquivo único, sem recurso externo
(sem fonte, sem CDN, sem imagem), com CSP via `<meta>` (sem
`frame-ancestors`, que só vale por header) e frame-buster em JS com
`try/catch`. Os dados vêm de `panel/demo-data.json`, gerado pelo próprio
projeto (`scripts/export_panel_data.py`), com fallback embutido.

## Fluxo de dados

```
IncomingMessage (validada por Pydantic)
  -> triage_message() -> Triage
  -> run_crew() -> DraftReply (validado por guardrail)
  -> ApprovalQueue: received -> triaged -> drafted -> awaiting_approval
  -> decisão humana: approved | edited (-> awaiting_approval) | rejected
  -> send() [só se approved] -> sent (com recibo, idempotente)
```

Cada transição gera um `AuditEvent` append-only.

## Módulos

| Módulo | Responsabilidade |
|---|---|
| `models.py` | Modelos Pydantic + máquina de estados + limites |
| `triage.py` | Triagem determinística (categoria, prioridade, golpe, injeção) |
| `crew.py` | Orquestração CrewAI + DemoLLM + modelos de rascunho |
| `guardrails.py` | Validação da saída dos agentes |
| `queue.py` | Fila SQLite + trava de envio + auditoria + DryRunSender |
| `redact.py` | Mascaramento de PII em logs |
| `pipeline.py` | Orquestração do fluxo completo |
| `demo_data.py` | Caixa de demonstração (8 mensagens) |
| `config.py` | Configuração por ambiente (fail-closed) |
| `cli.py` | Interface de linha de comando |

## Testes

- `test_triage.py` — categorias, golpe, injeção, validação de entrada.
- `test_queue_lock.py` — a trava de envio (11 testes).
- `test_guardrails.py` — guardrail + mascaramento de PII.
- `test_pipeline.py` — pipeline completo, determinismo, idempotência,
  CrewAI em modo demonstração, configuração.
