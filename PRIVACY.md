# Privacidade — equipe-atende — sua equipe de atendimento não dorme no ponto

- **Telemetria de terceiros: nenhuma.** Sem analytics, pixel ou fonte
  externa rastreável na demonstração.
- **Dado local fica local.** O que a interface guarda no navegador
  (localStorage/IndexedDB, quando usa) serve só ao funcionamento no
  próprio dispositivo, com expiração e caminho de apagar/exportar na
  própria interface quando há dado do usuário.
- **Cifra local (ESP-13, 21/12/2026):** o estado do painel guardado no
  navegador vai cifrado com AES-GCM 256 (WebCrypto), com chave não
  extraível no IndexedDB do próprio aparelho; o localStorage guarda só
  o texto cifrado. Dado antigo em claro migra na primeira gravação.
  Sem WebCrypto ou IndexedDB, nada é gravado em claro. Exportar e
  apagar os dados deste aparelho estão no próprio painel; apagar
  remove o texto cifrado e a chave.
- **Minimização:** só o campo necessário à tarefa; nada de CPF, senha
  ou dado sensível em log, URL ou armazenamento em claro.
- **Base legal e finalidade:** execução da tarefa pedida pelo usuário;
  nenhum compartilhamento com terceiros além do serviço que o próprio
  usuário configurar explicitamente.
- **Direitos:** apagar os dados locais do navegador encerra o
  tratamento local; dúvidas pelo canal do SECURITY.md.

## IA Aplicada — destino do prompt (ESP-13/21)

O texto enviado ao modelo vai somente ao provedor que o próprio usuário configurar (local ou terceiro declarado na configuração), minimizado antes do prompt, tratado como dado não confiável e com humano no circuito para qualquer decisão sobre pessoa. Registro de decisão sem o conteúdo sensível.

## Programa de governança em privacidade (LGPD, art. 50, 2026-12-27)

Dado central: o texto da mensagem do cliente, com nome e canal, que
no modo real é enviado ao provedor de LLM configurado pela loja para
redigir a resposta. Regras de boas práticas: mensagem suspeita nunca
alimenta o modelo, o conteúdo vai delimitado como dado e nunca como
instrução, a saída passa por guardrail e o envio final exige
aprovação humana registrada na fila.

Salvaguardas da avaliação de riscos: injeção de prompt e golpe são
triados antes do modelo; segredo pedido na resposta é barrado pelo
guardrail; o estado do painel no navegador vai cifrado com AES-GCM e
chave não extraível; a limitação adaptativa desta passada reduz
também a exposição desnecessária ao provedor sob sobrecarga, porque
mensagem recusada localmente não sai da máquina.

Plano de incidente: resposta errada aprovada por engano se trata
revogando o envio quando o canal permite, avisando o cliente pelo
canal oficial e registrando o item na fila para revisão da regra que
falhou. Efetividade demonstrável: fila com estados auditáveis,
nenhum envio sem aprovação provado por teste e revisão do programa a
cada rotação de especialistas.
