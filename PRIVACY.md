# Privacidade — equipe-atende — sua equipe de atendimento não dorme no ponto

- **Telemetria de terceiros: nenhuma.** Sem analytics, pixel ou fonte
  externa rastreável na demonstração.
- **Dado local fica local.** O que a interface guarda no navegador
  (localStorage/IndexedDB, quando usa) serve só ao funcionamento no
  próprio dispositivo, com expiração e caminho de apagar/exportar na
  própria interface quando há dado do usuário.
- **Minimização:** só o campo necessário à tarefa; nada de CPF, senha
  ou dado sensível em log, URL ou armazenamento em claro.
- **Base legal e finalidade:** execução da tarefa pedida pelo usuário;
  nenhum compartilhamento com terceiros além do serviço que o próprio
  usuário configurar explicitamente.
- **Direitos:** apagar os dados locais do navegador encerra o
  tratamento local; dúvidas pelo canal do SECURITY.md.

## IA Aplicada — destino do prompt (ESP-13/21)

O texto enviado ao modelo vai somente ao provedor que o próprio usuário configurar (local ou terceiro declarado na configuração), minimizado antes do prompt, tratado como dado não confiável e com humano no circuito para qualquer decisão sobre pessoa. Registro de decisão sem o conteúdo sensível.
