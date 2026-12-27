"""Limitacao adaptativa no cliente do provedor de LLM (A183, ESP-10).

Fonte: Google SRE Book, capitulo Handling Overload, secao Per-Customer
Limits. O provedor de LLM tem cota e recusa por sobrecarga (HTTP 429 e
afins). Insistir a cada mensagem piora a fila de todo mundo e queima a
cota da loja. Este cliente conta pedidos tentados e aceitos numa janela
declarada de 120 segundos e recusa localmente, sem chegar a rede, uma
fracao dos pedidos quando as recusas sobem: probabilidade de aceitar
igual a max(0, (aceitos - K x recusados) / (tentados + 1)), K igual a 2.

A recusa local nao perde a mensagem: o pipeline cai no rascunho de
contencao e a revisao humana, o mesmo caminho de falha fechada.
"""

from __future__ import annotations

import random
import time
from collections.abc import Callable


class LimitacaoAdaptativaLlm:
    """Contador de janela com recusa local probabilistica."""

    def __init__(
        self,
        janela_s: float = 120.0,
        k: float = 2.0,
        agora: Callable[[], float] = time.monotonic,
        sorteio: Callable[[], float] = random.random,
    ) -> None:
        self._janela_s = janela_s
        self._k = k
        self._agora = agora
        self._sorteio = sorteio
        self._tentados = 0
        self._aceitos = 0
        self._inicio = agora()

    def _rolar_janela(self) -> None:
        instante = self._agora()
        if instante - self._inicio >= self._janela_s:
            self._tentados = 0
            self._aceitos = 0
            self._inicio = instante

    def probabilidade_aceitar(self) -> float:
        self._rolar_janela()
        if self._tentados == 0:
            return 1.0
        recusados = self._tentados - self._aceitos
        p = (self._aceitos - self._k * recusados) / (self._tentados + 1)
        return min(1.0, max(0.0, p))

    def permitir_chamada(self) -> bool:
        """Decide antes da rede; False e recusa local, sem chamada."""
        probabilidade = self.probabilidade_aceitar()
        self._tentados += 1
        return self._sorteio() < probabilidade

    def registrar_aceito(self) -> None:
        self._rolar_janela()
        self._aceitos += 1

    def registrar_recusado(self) -> None:
        self._rolar_janela()

    def contadores(self) -> tuple[int, int]:
        self._rolar_janela()
        return self._tentados, self._aceitos
