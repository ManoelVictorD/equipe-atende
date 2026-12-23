# Runbook de operação: equipe-atende

Procedimento derivado do README, dos workflows em `.github/workflows/`
e de `docs/SLO.md` e `docs/ROLLBACK.md` deste repositório. Nada aqui
foi inventado: sem endpoint, contato ou etapa que o repositório não
tenha.

## Escopo

Equipe de agentes CrewAI que tria mensagens de WhatsApp e Instagram, redige a resposta e só envia com aprovação do dono. O robô nunca envia sozinho. O painel de demonstração é estático e publicado no GitHub Pages; a fila real roda local pela CLI.

## Subida local

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements-dev.txt
equipe-atende demo
equipe-atende queue
```

Aprovar um rascunho ainda não envia; o envio é passo separado e em dry-run por padrão, como mostra o README.

## Publicação

Push na branch principal dispara `ci.yml`, `canary-trava.yml`, `elevacao-esp.yml`, `fuzz.yml`, `pre-commit.yml`, `scorecard.yml`, `secret-scan.yml`, `socket.yml` e `zap.yml`. O workflow `pages.yml` publica o painel de demonstração em https://manoelvictord.github.io/equipe-atende/ e `release.yml` cuida das releases.

## Saúde e verificação

O `docs/SLO.md` fixa disponibilidade de 99,5% das verificações de uptime e console em janela móvel de 30 dias, com orçamento de erro de 0,5%. Orçamento consumido acima de 50% congela mudança não essencial até a recuperação verificada. Confira `uptime.yml` e o painel abrindo com console silencioso.

## Incidente

- Mensagem enviada sem aprovação é o incidente mais grave deste projeto: pare o envio, preserve a fila e a auditoria e só retome com a trava de aprovação provada por teste.
- Rascunho errado ou promessa indevida: o revisor e a triagem por regras são as camadas a conferir, nessa ordem.
- Roteiro geral em `INCIDENT-RESPONSE.md` na raiz.
- Registre o observado, o commit em produção e o horário antes de
  corrigir. Correção entra pelo fluxo normal, com CI verde, nunca por
  edição direta no artefato publicado.
- Vulnerabilidade ou segredo exposto nunca vai para issue pública:
  siga o canal privado de `SECURITY.md`.

## Rollback

- Identifique a última release ou tag boa em GitHub Releases.
- Restaure o artefato dela: no Pages, redeploy do commit da tag; no serviço, a imagem ou o binário da release, sem tocar dado do usuário nem a fila de aprovação.
- Verifique depois: demonstração abrindo, console limpo e suíte verde no commit restaurado.
- Registre causa e correção no `CHANGELOG.md` antes de nova release.
- Exercite este roteiro a cada release maior, como pede
  `docs/ROLLBACK.md`.

## Contatos e papéis

- Mantenedor: conta `ManoelVictorD` no GitHub, dona do repositório.
- Dúvida de uso e bug: templates de issue do repositório, sem dado
  pessoal nem segredo, conforme `SUPPORT.md`.
- Segurança: somente o relato privado descrito em `SECURITY.md`.
- Não há plantão, telefone nem e-mail de suporte publicados neste
  repositório; não prometa prazo fora de `SUPPORT.md` e `docs/SLO.md`.
