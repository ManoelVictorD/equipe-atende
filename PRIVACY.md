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
