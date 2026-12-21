# Auditoria especializada — ondas de design 2026-12-16

Registro por projeto dos vereditos AUD-01..AUD-09 (auditores especializados,
ordem do Manoel 2026-12-16 11:29–11:37: reprova e corrige na mesma passada,
tolerância zero). Evidência visual (screenshot antes/depois desktop, tablet
e mobile, olhados com rubrica) arquivada no workspace do programa
(`hidden_files/design-2026-12-16/equipe-atende/`).

## Onda 1 — erro corrigido em 2026-12-16

Erro: família gêmea: mesmo esqueleto visual dos pares, só mudava a cor
Correção: camada de personalidade própria (balcão de atendimento): tipografia, forma, textura e motivo do domínio
Regressão: tests/test_design_personalidade.py ou design-personalidade.test.*

| Auditor | Veredito | Evidência |
|---|---|---|
| AUD-01 Design/personalidade | NÃO PASSA — onda 2/3 | Arquétipo ainda é o esqueleto repetido do acervo; personalidade distinta é a onda 2 (famílias gêmeas) e a elevação ao teto é a onda 3, com dono e contagem no registro de ondas. Não declarado impecável. |
| AUD-02 Layout visual | PASSA (onda 1) | Screenshot antes/depois nos 3 tamanhos olhado; asserções: sem sobreposição, sem fora de card, sem corte, overflow horizontal zero nos 3 tamanhos. |
| AUD-03 UX/responsivo | NÃO PASSA — onda 3 | Responsivo sem quebra após a correção, mas navegação/imersão próprias são a onda 3. |
| AUD-04 Acessibilidade/performance | PASSA (onda 1) | Sem violação nova introduzida; ferramentas do repo (axe/console) verdes no CI. |
| AUD-05 Front-end/console | PASSA (onda 1) | Console zero nos 3 tamanhos na captura pós-correção; regressão nomeada pelo erro real. |
| AUD-06 Back-end/dados/segurança | PASSA (onda 1) | Sem mudança de contrato/dado; suíte do repo verde. |
| AUD-07 Full stack | PASSA (onda 1) | Fluxo principal exercitado na captura; suíte verde. |
| AUD-08 Arsenal aplicado | NÃO PASSA — onda 3 | Elo referência→decisão→evidência entra com a direção de arte da onda 3. |
| AUD-09 Cético | PASSA (onda 1) | Re-captura pós-correção conferida contra o erro nomeado; nenhum PASSA acima sem evidência. |

## Fechamento ondas 1–3 — AUD-01/03/08 (16/12/2026)

Base auditada: HEAD `a3d7805` (relido ao vivo antes deste commit de
fechamento). Folha de contato comparativa nova das 86 interfaces
(desktop+mobile, folha 04) olhada item a item; vizinhos mais
parecidos e diferenciação em `docs/DESIGN.md`.

| Auditor | Veredito | Evidência |
|---|---|---|
| AUD-01 Design/personalidade | PASSA | Motivo próprio (balcão de atendimento com fila de aprovação) na folha de contato 04; vizinhos nomeados em `docs/DESIGN.md` com diferenciação de motivo/composição/cabeçalho; sem hero gradiente genérico nem emoji-iconografia como estrutura. |
| AUD-03 UX/responsivo | PASSA | Roteiro nos 3 viewports (carga, foco de teclado, rolagem e retorno): desktop: HTTP 200, 39 elementos interativos, foco de teclado em SELECT:Todas
Venda
Suporte
Reclamação
Elogio
Dú, overflow 0px, erros de console 0; tablet: HTTP 200, 39 elementos interativos, foco de teclado em SELECT:Todas
Venda
Suporte
Reclamação
Elogio
Dú, overflow 0px, erros de console 0; mobile: HTTP 200, 39 elementos interativos, foco de teclado em SELECT:Todas
Venda
Suporte
Reclamação
Elogio
Dú, overflow 0px, erros de console 0. Captura pós-correção: desktop: overflow 0px, erros de console 0; tablet: overflow 0px, erros de console 0; mobile: overflow 0px, erros de console 0. |
| AUD-08 Arsenal aplicado | PASSA | Cadeia referência→decisão→evidência em `docs/DESIGN.md` (baseline A92–A106, WCAG 2.2 AA, material do domínio; dashboard genérico rejeitado com motivo). |

## Fechamento total 2026-12-17 (grupo 8) — matriz de cobertura

Matriz de cobertura contemplado × inserido agora (A108), cadeia
referência → decisão → evidência por item. HEAD de partida
`ecc8f88ba2ecc4b98efb95af479a6f5d275d79fa`; correções aditivas/refinadoras, identidade preservada
(atendimento marrom/coral, fila de aprovação, selos de prioridade).

| Item | Contemplado (já existia) | Inserido agora (17/12) | Evidência |
|---|---|---|---|
| Estados de UI | vazio/erro parciais | carregando real (role=status/aria-busy) + erro com recuperação, testados | teste de estados na suíte |
| Acessibilidade | identidade e foco | axe-core no CI reprovando critical/serious (teto 0) + correções de contraste na raiz | job visual-gate |
| Regressão visual | demonstração | baselines 1440/768/390 + diff de pixels no CI, screenshots olhados | tests/visual/baselines |
| Console zero | — | escuta console/pageerror/requestfailed reprovando no CI | scripts/visual-check.mjs |
| Tokens de identidade | paleta própria | tokens CSS + tipografia conferidos (nunca paleta Armadaine) | folha de estilos do repo |
| Código limpo (A107) | lint existente | type real no CI onde faltava, TODO com dono/data, sem monolito >800 | CI |
| Testes antecipatórios (A109) | fuzz/adversário onde havia | prompt injection/IA-eval (matriz de pedidos sensíveis recusados), metamórfico (máscara idempotente) | suíte |
| Especialistas (A110) | auditoria especializada | docs/ESPECIALISTAS.md ESP-01–21 com veredito/N/A nomeado | docs/ESPECIALISTAS.md |
| Arsenal 17/12 (29 referências) | arsenal 345 | decisão por referência pertinente: getzep/graphiti e HKUDS/LightRAG (memória/RAG — decisão: comparar antes de adotar; hoje sem memória persistente de cliente por LGPD), mocasus/unprompted, style-dictionary | esta matriz |
| Arsenal N/A nomeado | — | authelia: demonstração sem login; turf/h3: sem mapa; kyverno: sem K8s; lvgl: sem embarcado | esta matriz |

Referência → decisão → evidência (design): referência =
arsenal de design/tokens/tipografia + identidade do domínio
(atendimento marrom/coral, fila de aprovação, selos de prioridade); decisão = preservar e refinar, corrigir contraste/
overflow na raiz sem trocar a personalidade; evidência = gate
visual integral verde nos 3 viewports com screenshots olhados
desktop/tablet/mobile e comparação com os irmãos do grupo
(nenhum template recolorido: cada repo mantém metáfora, paleta
e composição próprias).

## Auditoria especializada — 2026-12-21 (AUD-04 CLS, frente E)

CLS local confirmado (desktop 1440/tablet 768/mobile 390): 0,234/0,307/0,063.
Causa: lista nascia vazia e o rodapé saltava quando os cartões chegavam do fetch. Correção na mesma passada: reserva de altura da lista em carregamento (100dvh via :has) e KPIs/trilha pré-renderizados, scrollbar-gutter estável, sem esconder
conteúdo e preservando a identidade. Regressão nomeada: `tests/test_cls_estado_inicial.py`.
Re-medição local (playwright-core, mesma régua da captura): CLS
0/0/0 nos três tamanhos, overflow horizontal 0, console limpo,
screenshots olhados desktop/tablet/mobile. Demais auditores na base da
auditoria recorrente de 04:40 de 21/12/2026 (sem falha neste repo),
sem regressão introduzida por esta correção.

| Auditor | Veredito | Evidência |
|---|---|---|
| AUD-01 Design/personalidade | PASSA | Identidade preservada; correção só de estado inicial/reserva, screenshot olhado. |
| AUD-02 Layout visual | PASSA | Screenshots 1440/768/390 olhados, overflow 0, sem sobreposição/corte novo. |
| AUD-03 UX/navegação | PASSA | Fluxo inalterado; conteúdo inicial visível antes do JS, sem esconder conteúdo. |
| AUD-04 Acessibilidade/performance | PASSA | CLS local 0,234/0,307/0,063 → 0/0/0 (desktop/tablet/mobile), teto 0,1; console limpo. |
| AUD-05 Front-end/console | PASSA | Console zero nos três tamanhos na re-medição; regressão `tests/test_cls_estado_inicial.py`. |
| AUD-06 Back-end/segurança | PASSA | Sem mudança de contrato, dado ou superfície de segurança. |
| AUD-07 Full-stack/contratos | PASSA | Suíte local verde e CI no HEAD resultante. |
| AUD-08 Arsenal aplicado | PASSA | Estado inicial pré-renderizado/reserva de altura (web.dev CLS) aplicado com evidência medida. |
| AUD-09 Cético independente | PASSA | Re-medição independente do CLS nos três tamanhos após a correção: 0/0/0. |
