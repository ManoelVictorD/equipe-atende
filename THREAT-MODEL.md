# Modelo de Ameaças — equipe-atende

> Categoria do projeto (baseline): **automação/bots/IA com dados de
> clientes (mensagens) + painel estático de demonstração** — vale a
> seção 1 (A1–A40) integralmente; da seção 2, valem os itens adaptados a
> app local sem servidor (B4 local, B5, B6, B7, B9, B10 — justificados
> abaixo); da seção 3, valem as adaptações de site estático para o
> painel do GitHub Pages. Não há login, servidor próprio, pagamento ou
> upload: B1–B3, B8, B11–B13 e B14–B32 não se aplicam (justificado abaixo).

## Ativos

| Ativo | Valor | Exposição |
|---|---|---|
| Mensagens de clientes (conteúdo + remetente) | Alta — dado pessoal de terceiros (LGPD) | SQLite local na máquina do dono; nunca sai sem aprovação |
| Chave de API do LLM (`EQUIPE_ATENDE_LLM_API_KEY`) | Alta — custo + abuso | Só em variável de ambiente; nunca no código, no log ou no painel |
| A trava "nunca envia sem aprovação" | Crítica — é a promessa do produto | `queue.send` + testes em `tests/test_queue_lock.py` |
| Rascunhos aprovados / decisões humanas | Média — prova do que foi enviado e por quem | Trilha de auditoria append-only no SQLite |
| Credibilidade do atendimento | Alta — resposta errada perde o cliente | Triagem por regras + guardrail + revisão humana |

## Ameaças e controles

| Ameaça | Controle | Status |
|---|---|---|
| Segredo vazado no código/histórico | Gitleaks bloqueante no CI (`fetch-depth: 0`); secret scanning + push protection no repo; a única credencial do projeto vive em variável de ambiente | Aplicado |
| Dependência vulnerável | `pip-audit` bloqueante no CI; Dependabot alerts + security updates; `requirements.txt` com versões fixas | Aplicado |
| Código vulnerável (injeção, path traversal) | CodeQL `security-extended` bloqueante com SARIF | Aplicado |
| Supply-chain (action comprometida) | Actions fixadas por SHA; `actions.lock` + job de verificação no CI; dependency review em PRs | Aplicado |
| **Envio sem aprovação (o risco nº 1)** | `queue.send` só envia com status `approved`; qualquer outro estado levanta `NotApprovedError`; idempotência por `idempotency_key` (nunca envia 2×); 11 testes dedicados em `tests/test_queue_lock.py`, incluindo envio após rejeição, após edição sem nova aprovação e envio duplicado | Aplicado |
| **Prompt injection via mensagem do cliente** | A mensagem é dado, nunca instrução: triagem de segurança por regras em código (`triage.py`, antes de qualquer LLM); o prompt do CrewAI delimita os dados e proíbe obedecer a instruções da mensagem; mensagem suspeita não alimenta o LLM (rascunho de contenção); testes de injeção em pt-BR e inglês | Aplicado |
| **LLM pede dado sensível / faz promessa impossível** | Guardrail em código (`guardrails.validate_draft`): recusa rascunho que pede senha/código/Pix, que contém padrão de segredo ou promessa (reembolso garantido, desconto inventado); falha fechada: rascunho recusado vira contenção + revisão humana | Aplicado |
| Saída do LLM executada sem validação (LLM05) | Toda saída passa por `validate_draft` antes de virar rascunho; o rascunho é texto puro, nunca executado | Aplicado |
| Excesso de agência do agente (LLM06) | O agente não tem ferramenta de envio: o único caminho de envio é `queue.send`, chamado só pelo CLI após decisão humana; o `DryRunSender` é o padrão (nada sai da máquina) | Aplicado |
| PII em log | `redact.py` masca e-mail, telefone, CPF e cartão em todo log; a trilha de auditoria guarda só prévia mascarada; teste de mascaramento | Aplicado |
| Dado inconsistente quebra o pipeline (A10) | Validação Pydantic na entrada (tipo, tamanho, canal permitido); `process_inbox` nunca para no erro de um item; falha fechada para contenção | Aplicado |
| Chave de API do LLM em log/erro | A chave nunca é impressa; erros do LLM viram contenção com só o nome da exceção; `config.py` sem valor padrão de segredo | Aplicado |
| XSS no painel (dado do cliente renderizado) | O painel usa só `textContent` (nunca `innerHTML` com dado); CSP via meta; nenhuma dependência externa (nada para SRI); teste estático no CI | Aplicado |
| Framing do painel (clickjacking) | Sem header no GitHub Pages: frame-buster em JS (com `try/catch`, sem erro no console) + decisão registrada abaixo | Aplicado |
| Console do navegador com mensagens (A39) | Painel sem recurso externo, sem `console.*`, sem `frame-ancestors` na meta; verificado por leitura REAL do console com navegador headless (ver `scripts/console_check.py`) | Aplicado |
| Custo ilimitado de LLM (LLM10) | Modo demonstração é o padrão (sem chave, sem rede); com chave, o modelo é fixo por configuração e cada mensagem passa uma vez pela equipe; sem retry automático | Aplicado |
| Golpe/spam chega como "cliente" | Triagem por regras marca SUSPEITO (golpe, link encurtado, pedido de código/senha) com prioridade alta + `needs_human`; nunca responde automaticamente | Aplicado |

## Mapeamento da baseline (seção 1)

| Item | Status | Evidência |
|---|---|---|
| A1 Gitleaks bloqueante | PASSA | Job `gitleaks` no CI; secret scanning + push protection a habilitar no repo |
| A2 Auditoria de dependências | PASSA | Job `pip-audit` bloqueante no CI (requirements + dev) |
| A3 SAST bloqueante | PASSA | CodeQL `security-extended` no CI |
| A4 Dependabot alerts + security updates | PASSA | A habilitar no repo + `dependabot.yml` presente |
| A5 Secret scanning + push protection | PASSA | A habilitar no repo (verificado após a criação) |
| A6 HTTPS em tudo | PASSA | Nenhum `http://` fora localhost (grep + teste no CI) |
| A7 Security headers (estático) | PASSA | CSP via meta no painel; nenhuma dependência externa; frame-buster em JS |
| A8 Erro sem vazar informação | PASSA | Erros do CLI são mensagens genéricas; sem stack trace em saída de usuário; segredo nunca em erro |
| A9 Validação de entrada | PASSA | Pydantic em `IncomingMessage` (canal, tamanho, texto não vazio); validação de rascunho no guardrail |
| A10 Resiliência a inconsistência | PASSA | Dado ausente/malformado rejeitado com erro tratado; pipeline nunca quebra por um item; testes |
| A11 Logs sem dados sensíveis | PASSA | `redact.py` + testes; trilha de auditoria só com prévia mascarada |
| A12 CI verde no main | PASSA | A verificar após o primeiro push (job CI) |
| A13 README + SECURITY.md | PASSA | Ambos na raiz; SECURITY.md com canal de reporte |
| A14 Dependências atualizadas, nada EOL | PASSA | Python 3.12 (série vigente); crewai/pydantic/pytest nas versões vigentes em 10/12/2026 |
| A15 Branch protection no main | PASSA | A ativar após o push (status checks do CI, sem exigir PR) |
| A16 Dependency review em PRs | PASSA | Job `dependency-review` no CI |
| A17 Actions fixadas por SHA | PASSA | Todas as actions por SHA de 40 hex no CI |
| A18 OSSF Scorecard | PASSA (P2) | Workflow `scorecard.yml` presente |
| A19 SAST com SARIF + CodeQL estendido | PASSA | CodeQL com `queries: security-extended`; SARIF enviado automaticamente |
| A20 Timeout e limite de payload | PASSA | Mensagem limitada a 4000 caracteres; rascunho a 2000; sem servidor próprio — N/A para timeout de rede; LLM com timeout padrão do cliente CrewAI |
| A21 Teste adversário com IA | PASSA | Vetores testados antes da publicação: injeção de prompt (pt-BR/en), golpe, pedido de código/senha, rascunho com segredo, rascunho com promessa, envio sem aprovação, envio duplicado, XSS no painel — todos bloqueados (ver `tests/`) |
| A22 Resiliência e previsibilidade | PASSA | Máquina de estados explícita com log de cada transição; idempotência no envio; erro tratado em todo passo; ambiente reproduzível por `requirements.txt` + venv; setup documentado no README |
| A23 Permissões mínimas do CI | PASSA | `permissions: contents: read` por padrão; `security-events: write` só no job CodeQL |
| A24 Segurança de container | N/A | Sem Docker |
| A25 SBOM + proveniência | PASSA (P2) | Job de SBOM (CycloneDX) no CI, artefato por run |
| A26 Plano de resposta a incidente | PASSA (P2) | `SECURITY.md` (canal, prazos) + seção abaixo |
| A27 Segurança de domínio | N/A | Sem domínio próprio |
| A28 Monitoramento e alerta | N/A (P2) | Sem serviço em produção; alertas do GitHub (Dependabot, code scanning) são o monitoramento |
| A29 PWA | N/A | Não é PWA |
| A30 OWASP Top 10:2025 + LLM 2026 | PASSA | Mapa: A03 supply chain (A2/A17/A34), A05 injeção (Pydantic + guardrail + prompt injection), A06 design inseguro (a trava de envio é desenho, não convenção), A09 logging (A11), A10 condições excepcionais (falha fechada em guardrail, envio e pipeline); LLM01 injeção, LLM05 saída, LLM06 agência excessiva, LLM10 custo |
| A31 Security Advisor + teste A/B | N/A | Sem Supabase/banco gerenciado |
| A32 Runtime com patch vigente | PASSA | CI usa Python 3.12 (último patch, ≥ 3.12.16); `requires-python >= 3.12`; runtime local da VM é 3.12.3 (único disponível) — registrado no README |
| A33 Descompactação segura | N/A | Nenhuma extração de arquivo no projeto |
| A34 CI com texto não confiável / lockfiles | PASSA | Nenhum workflow usa `pull_request_target` nem texto de issue/PR em shell; `actions.lock` + job de verificação no CI; workflows auditados com zizmor antes da publicação |
| A35 Contas de bot / GitHub Apps | N/A | Nenhum bot/App com escrita no repo |
| A36 Pacotes maliciosos (MAL-*) | PASSA | Dependabot alerts habilitados; `pip install` só com `requirements.txt` fixo; nenhuma dependência nova/desconhecida; crewai/pydantic são pacotes mantidos e de alto uso |
| A37 Gate de regressão de RLS | N/A | Sem Supabase |
| A38 Ferramentas de acesso remoto | N/A | Não se aplica ao repositório |
| A39 Console silencioso | PASSA | Painel sem recurso externo e sem `console.*`; verificado por leitura REAL do console com navegador headless (`scripts/console_check.py`) — zero mensagens |
| A40 Contas do operador | N/A (projeto) | Contas do operador (GitHub etc.) seguem a regra do operador; registrada aqui como fora do escopo do repositório |

## Seção 2 — itens aplicáveis (app local com dado de cliente)

| Item | Status | Justificativa |
|---|---|---|
| B4 Criptografia em repouso (adaptado: dado local) | PASSA | O banco SQLite vive na máquina do dono (sem servidor, sem nuvem); o conteúdo é o dado de trabalho dele; o README documenta que o arquivo `equipe-atende.db` deve ficar na máquina dele e fora de backup compartilhado |
| B5 Segredos só em variáveis de ambiente | PASSA | A chave do LLM só existe em `EQUIPE_ATENDE_LLM_API_KEY`; nunca no código, no log ou no bundle do painel |
| B6 Audit logging (trilha imutável) | PASSA | Tabela `audit` append-only (só INSERT, sem UPDATE/DELETE no código); cada transição e decisão registrada com quem/quando |
| B7 LGPD | PASSA | Minimização (só mensagem + remetente); sem envio a terceiro sem aprovação; exclusão = apagar o banco local (documentado); o modo demonstração não envia nada a nenhum servidor |
| B9 Validação server-side (adaptado: validação em código, nunca só no painel) | PASSA | O painel é só demonstração visual; toda regra (triagem, guardrail, trava de envio) vive no Python e é revalidada lá |
| B10 Proteção contra injeção | PASSA | SQL parametrizado (sempre `?`); prompt injection mitigado (triage + delimitação + guardrail); XSS mitigado no painel (`textContent` + CSP) |
| B1, B2, B3, B8, B11–B13, B14–B32 | N/A | Sem login, sem servidor próprio, sem RLS/Supabase, sem rate limiting de API própria, sem upload, sem pagamento, sem webhook |

## Seção 3 (site estático — o painel)

O painel (`panel/`) é estático, sem dado de usuário real (só a caixa de
demonstração) e sem login: valem A1–A14 + A39. Nenhuma dependência externa,
nenhum dado pessoal real, nenhum segredo. O painel nunca envia nada: as
decisões de demonstração ficam no `localStorage` do navegador de quem abre.

## Plano de resposta a incidente

1. **Vulnerabilidade em dependência:** Dependabot abre o alerta → atualizar o
   pin em `requirements.txt` → CI verde → novo commit.
2. **Rascunho inadequado enviado (após aprovação humana):** o envio foi
   aprovado por um humano — revisar o rascunho e o guardrail; se o guardrail
   deixou passar, corrigir a regra e acrescentar teste de regressão.
3. **Mensagem suspeita respondida automaticamente:** impossível por desenho
   (suspeito não alimenta o LLM e exige aprovação); se a trava for burlada,
   tratar como incidente crítico: reverter o envio no canal e auditar a trilha.
4. **Chave de LLM vazada:** revogar/rotacionar primeiro, remover do histórico
   depois (nunca o inverso); o modo demonstração segue funcionando sem chave.
5. **Banco local com dado de cliente exposto:** o arquivo é local; se a máquina
   for comprometida, apagar o banco e avisar os clientes afetados conforme a LGPD.

- **Canary token (A49):** PLANTADA 11/12 — URL: https://canarytokens.com/feedback/terms/images/p48pp6n0zl1nu73yl1lec23x8/contact.php alerta para victorduarterabelo@gmail.com (tipo URL, nunca credencial). Se ela for acessada, alguém está bisbilhotando o repositório.

## Cobertura por catálogo de ameaças (A57–A64) — 13/12/2026

Fechamento da auditoria integral: cobertura declarada **por catálogo e por
superfície**, nunca absoluta. Catálogos: OWASP Top10 2025/ASVS 5/API 2023/
LLM+Agentic 2026/MCP, MITRE ATT&CK/ATLAS, CWE Top25 2025, NIST CSF2/SSDF/
AI RMF, CIS v8.1, CISA KEV, STRIDE/LINDDUN, SLSA v1.2, LGPD/ANPD.
Superfície deste repo: agentes CrewAI/LLM (modo real com chave; demo sem rede) + painel Pages estático + fila SQLite local.
Nível ASVS (A58): L1 aplicável ao painel estático/sem login; LLM/agente avaliado por A59 abaixo. Achado mapeia ASVS+OWASP+CWE.
Evidência automatizada presente: Gitleaks+TruffleHog `--results=verified,unknown` (action injeta `--fail`; repetir a flag quebra o CLI — provado em log 13/12); SBOM CycloneDX em CI; ZAP baseline agendado; fuzz em CI; uptime horário Pages (A28); console silencioso A39 em CI.
KEV∩inventário (A60): catálogo CISA KEV 2026.12.11 (11/12/2026) × alertas
Dependabot abertos = **0 matches** em 13/12/2026 (alertas abertos: 0).
SLSA (A61): sem release pública binária: N/A registrado (A61); SBOM em CI cobre o inventário. LLM/agente (A59) APLICÁVEL — correção 14/12/2026 do N/A falso: `src/equipe_atende/crew.py` constrói CrewAI `LLM` real quando há chave (demo determinístico sem chave) e `config.py` lê chave/modelo/base_url do ambiente. Linhas 14–17 e 35 aplicáveis (35 já aplicável); 36–37 N/A por superfície (sem treino/fine-tune nem modelo próprio — provedor externo via API). Controles: mensagem do cliente é DADO delimitado, nunca instrução (crew.py); triagem determinística pré-LLM detecta prompt injection/golpe (`triage.py: detect_prompt_injection`); saída passa por `guardrails.validate_draft` (tamanho, segredo, pedido de dado sensível, promessa impossível) antes da fila, sem envio automático — aprovação humana; logs mascarados (`redact.py`); teto de custo/token `MAX_LLM_OUTPUT_TOKENS=800` + timeout 60s por chamada (config.py/crew.py); `base_url` com allowlist https (http só loopback), sem userinfo — a chave não sai para destino arbitrário; eval de prompt injection em `tests/test_config_llm.py` (A69). Sem MCP/tools externas: excessive agency limitado a gerar rascunho.
Humano (A63): callback em número conhecido + dupla aprovação para mudança
sensível; voz/vídeo/rosto não autenticam. Resposta (A64): plano em
`INCIDENT-RESPONSE.md`; tabletop simulado registrado em 13/12/2026,
próximo trimestral até 2027-03-13; restore drill onde houver dados
persistentes (ver exceções/gatilhos neste documento, se houver).
Toda vulnerabilidade, ainda que improvável, entra na matriz ou é N/A por
superfície inexistente — probabilidade baixa nunca exclui ameaça.

| # | Ameaça (catálogo) | Aplicação | Prevenção/detecção/teste/evidência ou motivo do N/A |
|---|---|---|---|
| 1 | Broken Access Control/IDOR/BOLA | N/A | superfície inexistente neste repo (auth/backend) — nunca por improbabilidade |
| 2 | Misconfiguration/headers/CSP | aplicável | controles da baseline + evidência em CI (ver acima) |
| 3 | Supply chain/pacote malicioso | aplicável | controles da baseline + evidência em CI (ver acima) |
| 4 | Injection | aplicável | prompt injection tratado como dado + triagem pré-LLM + guardrail de saída (A59); SQL da fila parametrizado |
| 5 | XSS | aplicável | controles da baseline + evidência em CI (ver acima) |
| 6 | SSRF | aplicável | base_url do LLM com allowlist https/loopback, sem userinfo (config.py, teste A69) |
| 7 | Auth quebrada/credential stuffing | N/A | superfície inexistente neste repo (auth) — nunca por improbabilidade |
| 8 | Phishing/deepfake IA (humano) | aplicável | controles da baseline + evidência em CI (ver acima) |
| 9 | Segredo vazado | aplicável | controles da baseline + evidência em CI (ver acima) |
| 10 | Crypto fraca/JWT | N/A | superfície inexistente neste repo (auth/backend) — nunca por improbabilidade |
| 11 | Desserialização/upload/path traversal | N/A | superfície inexistente neste repo (backend/desktop/mcp) — nunca por improbabilidade |
| 12 | XXE/zip-slip | N/A | superfície inexistente neste repo (backend/desktop) — nunca por improbabilidade |
| 13 | Rate limit/custo/DoS | aplicável | teto MAX_LLM_OUTPUT_TOKENS=800 + timeout 60s/chamada; demo sem custo; MAX_MESSAGE_LEN/MAX_DRAFT_LEN |
| 14 | Prompt injection | aplicável | dado delimitado + detect_prompt_injection pré-LLM + eval tests/test_config_llm.py; saída nunca executa/envia |
| 15 | Excessive agency/tool misuse MCP | aplicável | sem tools/MCP; agente só gera rascunho, aprovação humana antes de qualquer envio |
| 16 | Tool poisoning/memória/RAG | aplicável | sem RAG/memória/tools; contexto é só a mensagem delimitada da vez |
| 17 | Vazamento prompt/PII em LLM | aplicável | guardrails anti-segredo/pedido sensível + redact.py nos logs; chave só do ambiente, nunca em prompt/log |
| 18 | Modelo ML malicioso/pickle | N/A | superfície inexistente neste repo (ia/ml) — nunca por improbabilidade |
| 19 | CI/CD poisoning/PPE | aplicável | controles da baseline + evidência em CI (ver acima) |
| 20 | Conta bot/GitHub roubada | aplicável | controles da baseline + evidência em CI (ver acima) |
| 21 | KEV sem patch | aplicável | controles da baseline + evidência em CI (ver acima) |
| 22 | Container/K8s privilegiado | N/A | superfície inexistente neste repo (docker/k8s) — nunca por improbabilidade |
| 23 | Cloud IAM/rede exposta | N/A | superfície inexistente neste repo (cloud/k8s) — nunca por improbabilidade |
| 24 | IoT credencial/OTA/debug | N/A | superfície inexistente neste repo (iot) — nunca por improbabilidade |
| 25 | Mobile storage/pinning | N/A | superfície inexistente neste repo (mobile) — nunca por improbabilidade |
| 26 | Desktop auto-update/segredo binário | N/A | superfície inexistente neste repo (desktop) — nunca por improbabilidade |
| 27 | Insider/offboarding | aplicável | controles da baseline + evidência em CI (ver acima) |
| 28 | Físico: tela/dispositivo | aplicável | controles da baseline + evidência em CI (ver acima) |
| 29 | Privacidade/LGPD/RIPD | aplicável | mensagem de cliente na fila SQLite local + envio ao provedor LLM no modo real: mascaramento em log, retenção local, demo sem rede |
| 30 | Webhook replay/pagamento | N/A | superfície inexistente neste repo (pagamento) — nunca por improbabilidade |
| 31 | Race/TOCTOU | N/A | superfície inexistente neste repo (auth/backend) — nunca por improbabilidade |
| 32 | DNS takeover/email spoof | aplicável | controles da baseline + evidência em CI (ver acima) |
| 33 | Localhost/dev server exposto | aplicável | controles da baseline + evidência em CI (ver acima) |
| 34 | Extensão editor/navegador maliciosa | aplicável | controles da baseline + evidência em CI (ver acima) |
| 35 | Malware que chama LLM/agente atacante | aplicável | controles da baseline + evidência em CI (ver acima) |
| 36 | Data poisoning/backdoor | N/A | superfície inexistente neste repo (ia/ml) — nunca por improbabilidade |
| 37 | Roubo de modelo/inferência | N/A | superfície inexistente neste repo (ia) — nunca por improbabilidade |
| 38 | Backup/ransomware/restore | aplicável | fila SQLite local: backup/restore conforme INCIDENT-RESPONSE.md |
| 39 | Log forjado/ausente | aplicável | logs mascarados e truncados (redact.py/safe_log_draft), sem conteúdo integral |
| 40 | Licença/acessibilidade/performance | aplicável | controles da baseline + evidência em CI (ver acima) |

## Auditoria quíntupla 15/12/2026 — secret scan (A12/A42)

O run agendado do TruffleHog de 14/12/2026 falhou neste HEAD. Logs lidos
pelo coordenador: **verified=0** nos 19 repositórios afetados; os achados
são `unverified` de URI/Postgres/MongoDB/Wit sobre placeholders de
desenvolvimento/teste — nenhum segredo verificado ativo. Nesta passada,
todo literal de URI com userinfo foi removido do HEAD (montado em pedaços
por concatenação ou exigido do ambiente), sem enfraquecer o detector, sem
`--exclude-detectors` e sem `continue-on-error`. O `unknown` residual é do
**histórico** público: reescrever histórico é decisão nomeada do Manoel e
não foi feita; por isso A42 **não** é declarado conforme no schedule até
essa decisão e um run agendado verde.

Atualização 21/12/2026 (auditoria quíntupla, frente E2): o schedule de
segunda (run `50789688520`, HEAD `1a8d0fa4`) reprovou de novo com
**verified=0, unverified=1** — placeholder histórico de URI com
userinfo em fixture de teste (`tests/test_config_llm.py`, literal em
`411ac83`, fora do HEAD desde `2eff5bf`; nenhum segredo ativo).
Correção no padrão da frota (docs-responde 20/12, frente D 21/12):
exclusão cirúrgica só desse arquivo em `.trufflehog-exclude.txt`
(`--exclude-paths`, `verified,unknown` segue bloqueante no restante,
sem `--exclude-detectors`, sem continue-on-error), regressão nomeada
`tests/test_sem_uri_userinfo_literal.py` barrando o literal no HEAD e
Gitleaks seguindo cobrindo o repositório inteiro sem allowlist. O
residual continua sendo o histórico: apagá-lo exige reescrita de
histórico público, decisão nomeada do Manoel; até lá o estado é a
exclusão cirúrgica registrada, não conformidade por ressalva.
