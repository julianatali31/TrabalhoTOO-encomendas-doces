"""Estados da encomenda.  [padrao STATE]

Fluxo:

    Novo --confirmar--> EmProducao --marcar_pronto--> Pronto --entregar--> Entregue
     |                      |                           |
     +----------------------+---------------------------+--> Cancelado
"""

from __future__ import annotations

from abc import ABC
from typing import TYPE_CHECKING

from doceria.erros import TransicaoInvalida

if TYPE_CHECKING:  # evita import circular: so o verificador de tipos le isto
    from doceria.descontos import EstrategiaDesconto
    from doceria.pedido import ItemPedido, Pedido
    from doceria.produto import Produto


class EstadoPedido(ABC):
    """O que a encomenda aceita agora.

    Nao guarda dado nenhum do pedido, so comportamento.
    """

    nome: str = "indefinido"

    def adicionar_item(self, pedido: Pedido, produto: Produto, quantidade) -> ItemPedido:
        self._recusar("adicionar item")

    def aplicar_estrategia(self, pedido: Pedido, estrategia: EstrategiaDesconto) -> None:
        self._recusar("mudar o desconto")

    def confirmar(self, pedido: Pedido) -> None:
        self._recusar("confirmar")

    def marcar_pronto(self, pedido: Pedido) -> None:
        self._recusar("marcar como pronto")

    def entregar(self, pedido: Pedido) -> None:
        self._recusar("entregar")

    def cancelar(self, pedido: Pedido) -> None:
        self._recusar("cancelar")

    def editavel(self) -> bool:
        """Se os itens e o desconto ainda podem mudar."""
        return False

    def insumos_estornaveis(self) -> bool:
        """Se cancelar agora devolveria os ingredientes ao estoque.

        Falso em "nova" porque nada foi reservado ainda, e falso em
        "entregue" porque os doces foram consumidos: em nenhum dos dois
        casos existe insumo para voltar a prateleira.
        """
        return False

    def final(self) -> bool:
        """Estado terminal: nao sai mais dele."""
        return False

    def _recusar(self, acao: str):
        raise TransicaoInvalida(f"Nao da para {acao}: a encomenda esta {self.nome}")

    def __str__(self) -> str:
        return self.nome


class Novo(EstadoPedido):
    """Encomenda sendo montada. Ainda nao mexeu no estoque."""

    nome = "nova"

    def adicionar_item(self, pedido: Pedido, produto: Produto, quantidade) -> ItemPedido:
        return pedido._registrar_item(produto, quantidade)

    def aplicar_estrategia(self, pedido: Pedido, estrategia: EstrategiaDesconto) -> None:
        pedido._definir_estrategia(estrategia)

    def confirmar(self, pedido: Pedido) -> None:
    
        pedido._exigir_itens()
        pedido._reservar_insumos()
        pedido._definir_estado(EmProducao())

    def cancelar(self, pedido: Pedido) -> None:
        """Cancelar encomenda nova nao estorna nada: nunca houve reserva."""
        pedido._definir_estado(Cancelado())

    def editavel(self) -> bool:
        return True


class EmProducao(EstadoPedido):
    """Insumos reservados, doce sendo feito.

    Recusa item novo. Aceitar um item aqui significaria que a massa ja
    esta na batedeira e alguem acrescentou mais tres cookies ao pedido
    sem reservar os ingredientes deles.
    """

    nome = "em producao"

    def marcar_pronto(self, pedido: Pedido) -> None:
        pedido._definir_estado(Pronto())

    def cancelar(self, pedido: Pedido) -> None:
        pedido._devolver_insumos()
        pedido._definir_estado(Cancelado())

    def insumos_estornaveis(self) -> bool:
        return True


class Pronto(EstadoPedido):
    """Doce feito, esperando o cliente retirar ou receber."""

    nome = "pronta para entrega"

    def entregar(self, pedido: Pedido) -> None:
        pedido._definir_estado(Entregue())

    def cancelar(self, pedido: Pedido) -> None:
        pedido._devolver_insumos()
        pedido._definir_estado(Cancelado())

    def insumos_estornaveis(self) -> bool:
        return True


class Entregue(EstadoPedido):
    """Estado terminal: encomenda entregue e paga.

    Recusa cancelamento de proposito. Depois que o cliente levou os
    cookies, nao existe "devolver os ingredientes ao estoque": eles foram
    comidos. Cancelar aqui inflaria o estoque com farinha que nao existe,
    e todo custo calculado depois disso sairia errado.

    O jeito certo de tratar devolucao seria um estado proprio, com
    estorno financeiro e sem estorno de insumo. Esta fora do escopo, e
    esta registrado como limitacao conhecida no README.
    """

    nome = "entregue"

    def final(self) -> bool:
        return True


class Cancelado(EstadoPedido):
    """Estado terminal. Recusa tudo, inclusive um segundo cancelamento.

    O segundo cancelamento e o caso que mais importa: sem essa recusa,
    cancelar duas vezes estornaria os insumos duas vezes, e o estoque
    passaria a mostrar mais ingrediente do que existe na prateleira.
    """

    nome = "cancelada"

    def final(self) -> bool:
        return True
