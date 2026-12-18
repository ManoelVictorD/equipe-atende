# Model card — equipe-atende (ESP-21)

CrewAI com LLM (gpt-4o-mini padrão): destino do prompt declarado, guardrails de saída e aprovação humana.

- **Uso pretendido / fora de escopo:** conforme README; decisão sobre pessoa nunca automática sem revisão humana.
- **Dados e base legal:** texto do usuário é dado, delimitado como não confiável (prompt injection entrada+saída); minimização antes do prompt; nenhum dado além do necessário sai para o provedor configurado pelo próprio usuário.
- **Avaliação:** testes de LLM/avaliação do repositório (golden set) medem recusa sem base e citação de fonte; sem número inventado.
- **Limites/fallback:** sem base documental ou sem provedor, recusa/fallback determinístico; custo e latência por chamada são do provedor escolhido.
