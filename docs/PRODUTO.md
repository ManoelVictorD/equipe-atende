# Produto - equipe-atende - sua equipe de atendimento não dorme no ponto



## Persona
Quem sente a dor que este projeto resolve, no contexto de uso real
descrito no README. Sem persona inventada além do uso documentado.

## Métrica de sucesso
A tarefa principal conclui sem erro e sem vazamento: suíte verde,
console limpo, demonstração abrindo e fluxo principal executável de
ponta a ponta por um usuário novo seguindo o "Como usar".

## Critérios de aceite
- Fluxo principal funciona como documentado, com estados de erro claros.
- Nenhum dado sai do dispositivo/serviço sem necessidade declarada
  (ver PRIVACY.md quando aplicável).
- Acessível por teclado, com foco visível e movimento reduzido.
- Regressão coberta por teste automatizado no CI.

## Árvore de oportunidade e solução (OST)

- **Resultado:** dono de pequena empresa responde rápido no WhatsApp e
  no Instagram sem perder venda e sem robô falando sozinho em nome dele.
- **North Star (registrada nesta passada, sem telemetria afirmada):**
  rascunhos aprovados pelo dono e enviados uma única vez, com tempo de
  resposta menor que o manual. É definição registrada a partir da
  métrica de sucesso acima; nenhum valor é afirmado sem medição real.
- **Oportunidades (dor real):**
  1. Mensagem sem resposta por horas vira venda do concorrente.
  2. Agente que envia sozinho promete preço, prazo e desconto sem dono.
  3. Golpe e injeção chegam disfarçados de mensagem de cliente.
  4. Ferramenta paga em dólar pesa para quem vende pelo celular.
- **Soluções comparadas:**
  | Solução | Decisão | Motivo |
  |---|---|---|
  | Triagem por regras, redação por agentes e revisão antes da fila | Adotada | Velocidade de rascunho com freio humano sempre |
  | Fila de aprovação com um toque e envio idempotente | Adotada | O dono decide; o mesmo item nunca sai duas vezes |
  | Envio autônomo com confiança alta do modelo | Descartada | Um envio errado em nome da loja custa a reputação inteira |
  | Atendimento por voz com agente falando ao telefone | Adiada | Superfície nova de erro antes de provar a fila de texto |
- **Teste de suposição:** hipótese de que aprovar rascunho pronto é tão
  mais rápido que escrever do zero que o dono mantém o hábito diário.
  Limiar declarado como hipótese antes de medir: pelo menos 8 em cada 10
  rascunhos da caixa de demonstração são aprovados ou editados em menos
  de um minuto cada em teste moderado.

## Classificação de Kano

Origem: hipótese fundamentada no uso documentado neste repositório, sem
amostra de usuários. Nenhum coeficiente é afirmado; coeficiente só entra
com o par de perguntas funcional e disfuncional aplicado a amostra real.
Regra: funcionalidade Obrigatória incompleta reprova o lançamento.

| Funcionalidade | Classe | Justificativa |
|---|---|---|
| Envio só de item aprovado, sem exceção | Obrigatória | Robô falando sozinho é exatamente o risco que o produto nega |
| Envio idempotente, nunca duas vezes | Obrigatória | Mensagem duplicada para cliente parece amadorismo e spam |
| Triagem que sinaliza golpe e injeção | Obrigatória | Rascunho para golpista sem alerta coloca o dono em risco |
| Qualidade do rascunho em pt-BR, tom cordial e direto | Unidimensional | Quanto menos edição, mais tempo o dono economiza |
| Prioridade da fila por categoria e urgência | Unidimensional | Responder primeiro quem vai comprar muda o resultado do dia |
| Modo demonstração completo sem chave e sem custo | Atrativa | Testar a equipe inteira de graça surpreende quem espera paywall |
| Revisor que devolve versão final e contém rascunho recusado | Atrativa | Freio de qualidade visível aumenta a confiança para aprovar rápido |
| Painel de demonstração público | Indiferente | Mostra o conceito, não atende cliente de verdade |
| Dry-run como padrão de envio | Indiferente | Proteção de bastidor que não aparece no uso maduro |
| Envio autônomo quando o modelo está confiante | Reversa | Quebra a promessa central e afasta o dono que quer controle |
