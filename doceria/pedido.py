"""Pedido (a encomenda) e seus itens.

O Pedido nao decide sozinho o que aceita: ele delega ao objeto de estado.
Todos os metodos publicos tem uma linha so:

    def confirmar(self):
        self._estado.confirmar(self)

Isso e o padrao State em uso. A alternativa seria um `if self._estado ==
...` dentro de cada metodo, que e justamente o que o padrao existe para
eliminar.

Os metodos que comecam com _ sao a porta que o Pedido abre para os seus
estados. Eles sao mecanica (guardar item, trocar estado, chamar o
estoque), nunca decisao. A decisao fica toda nas classes de estado e a
mecanica toda aqui, sem os dois lados duplicarem o outro.
"""

from __future__ import annotations

from dataclasses import dataclass
from decimal import ROUND_HALF_UP, Decimal

from doceria.descontos import EstrategiaDesconto, SemDesconto
from doceria.erros import PedidoVazio, QuantidadeInvalida
from doceria.estados import EstadoPedido, Novo
from doceria.produto import Produto

CENTAVOS = Decimal("0.01")


@dataclass(frozen=True)
class ItemPedido:
    """Uma linha da encomenda, com preco e custo congelados.

    Congelar o custo e deliberado. Se a manteiga subir na semana que vem,
    o lucro desta encomenda nao pode mudar: ele foi o que foi no dia em
    que o pedido foi feito. Por isso `custo_unitario` e copiado do produto
    no momento da criacao, em vez de ser consultado toda vez.

    frozen=True garante que ninguem altere a linha depois.
    """

    produto: Produto
    quantidade: Decimal
    preco_unitario: Decimal
    custo_unitario: Decimal

    def subtotal(self) -> Decimal:
        return (self.quantidade * self.preco_unitario).quantize(CENTAVOS, rounding=ROUND_HALF_UP)

    def custo(self) -> Decimal:
        return (self.quantidade * self.custo_unitario).quantize(CENTAVOS, rounding=ROUND_HALF_UP)

    def __str__(self) -> str:
        return (
            f"{self.quantidade:>4g} x {self.produto.nome:<24} "
            f"R$ {self.preco_unitario:>6.2f}  =  R$ {self.subtotal():>8.2f}"
        )


class Pedido:
    """Encomenda de um cliente, com ciclo de vida controlado por estado."""

    def __init__(self, numero: int, cliente: str) -> None:
        self.numero = numero
        self.cliente = cliente
        self._itens: list[ItemPedido] = []
        self._estado: EstadoPedido = Novo()
        self._estrategia: EstrategiaDesconto = SemDesconto()

    # ------------------------------------------------------------------
    # Consultas
    # ------------------------------------------------------------------

    @property
    def estado(self) -> EstadoPedido:
        return self._estado

    @property
    def estrategia_desconto(self) -> EstrategiaDesconto:
        return self._estrategia

    @property
    def itens(self) -> tuple[ItemPedido, ...]:
        """Tupla, nao lista: ninguem insere item por fora, driblando o estado."""
        return tuple(self._itens)

    def quantidade_total(self) -> Decimal:
        return sum((item.quantidade for item in self._itens), Decimal(0))

    def subtotal(self) -> Decimal:
        return sum((item.subtotal() for item in self._itens), Decimal(0))

    def custo_total(self) -> Decimal:
        return sum((item.custo() for item in self._itens), Decimal(0))

    def desconto(self) -> Decimal:
        """Pergunta a estrategia atual quanto descontar.  [STRATEGY]"""
        return self._estrategia.calcular(self.subtotal(), self.quantidade_total())

    def total(self) -> Decimal:
        return self.subtotal() - self.desconto()

    def lucro(self) -> Decimal:
        return self.total() - self.custo_total()

    def margem_percentual(self) -> Decimal:
        total = self.total()
        if total <= 0:
            return Decimal(0)
        return (self.lucro() / total * 100).quantize(CENTAVOS, rounding=ROUND_HALF_UP)

    def no_prejuizo(self) -> bool:
        return self.lucro() < 0

    # ------------------------------------------------------------------
    # Operacoes: toda decisao e do estado atual
    # ------------------------------------------------------------------

    def adicionar_item(self, produto: Produto, quantidade) -> ItemPedido:
        return self._estado.adicionar_item(self, produto, quantidade)

    def aplicar_estrategia(self, estrategia: EstrategiaDesconto) -> None:
        self._estado.aplicar_estrategia(self, estrategia)

    def confirmar(self) -> None:
        self._estado.confirmar(self)

    def marcar_pronto(self) -> None:
        self._estado.marcar_pronto(self)

    def entregar(self) -> None:
        self._estado.entregar(self)

    def cancelar(self) -> None:
        self._estado.cancelar(self)

    # ------------------------------------------------------------------
    # Mecanica interna, usada pelos estados
    # ------------------------------------------------------------------

    def _registrar_item(self, produto: Produto, quantidade) -> ItemPedido:
        quantidade = Decimal(str(quantidade))
        if quantidade <= 0:
            raise QuantidadeInvalida(
                f"A quantidade do item precisa ser positiva (recebi {quantidade:g})"
            )
        item = ItemPedido(
            produto=produto,
            quantidade=quantidade,
            preco_unitario=produto.preco_venda,
            custo_unitario=produto.custo_unitario(),
        )
        self._itens.append(item)
        return item

    def _definir_estrategia(self, estrategia: EstrategiaDesconto) -> None:
        self._estrategia = estrategia

    def _definir_estado(self, estado: EstadoPedido) -> None:
        self._estado = estado

    def _exigir_itens(self) -> None:
        if not self._itens:
            raise PedidoVazio(f"A encomenda #{self.numero} nao tem nenhum item")

    def _reservar_insumos(self) -> None:
        """Polimorfismo: cada tipo de produto sabe o que reservar.

        O laco nao pergunta se o produto tem receita. Doce de receita
        consome ingredientes, revenda nao faz nada, e daqui os dois
        parecem iguais.
        """
        for item in self._itens:
            item.produto.reservar_insumos(item.quantidade)

    def _devolver_insumos(self) -> None:
        for item in self._itens:
            item.produto.devolver_insumos(item.quantidade)

    def __str__(self) -> str:
        return (
            f"Encomenda #{self.numero} ({self.cliente}) [{self._estado}] "
            f"total R$ {self.total():.2f} | lucro R$ {self.lucro():.2f} "
            f"({self.margem_percentual():.2f}%)"
        )
