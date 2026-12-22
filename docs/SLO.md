# SLO e recuperação — equipe-atende — sua equipe de atendimento não dorme no ponto

- **Alvo (SLO):** disponibilidade de **99,5%** das verificações de
  uptime/console em janela móvel de 30 dias (demonstração/serviço
  disponível, íntegro e com console silencioso).
- **Orçamento de erro (error budget):** 0,5% das verificações em
  30 dias (equivalente a cerca de 3h36 de indisponibilidade no mês);
  orçamento consumido acima de 50% congela mudança não essencial até
  a recuperação verificada, e orçamento esgotado prioriza
  confiabilidade sobre funcionalidade nova.
- **Detecção:** workflow de uptime/console do CI; falha abre alerta e
  só fecha com recuperação verificada, nunca por silêncio.
- **Recuperação:** rollback pela release anterior (docs/ROLLBACK.md);
  dado local do usuário não é tocado pela recuperação.
- **Revisão:** SLO e orçamento revistos a cada rotação de especialistas.
