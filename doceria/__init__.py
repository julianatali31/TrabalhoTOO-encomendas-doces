"""Sistema de encomendas de uma confeitaria, em Python puro.

    from doceria import Ingrediente, Receita, ProdutoFactory, Pedido
"""

from doceria.descontos import (
    CupomValorFixo,
    DescontoPercentual,
    DescontoPorQuantidade,
    EstrategiaDesconto,
    SemDesconto,
)
from doceria.erros import ErroDeDominio
from doceria.estados import (
    Cancelado,
    EmProducao,
    Entregue,
    EstadoPedido,
    Novo,
    Pronto,
)
from doceria.ingrediente import Ingrediente
from doceria.pedido import ItemPedido, Pedido
from doceria.produto import DoceDeReceita, DoceRevenda, Produto, ProdutoFactory
from doceria.receita import ItemReceita, Receita

__all__ = [
    "Cancelado",
    "CupomValorFixo",
    "DescontoPercentual",
    "DescontoPorQuantidade",
    "DoceDeReceita",
    "DoceRevenda",
    "EmProducao",
    "Entregue",
    "ErroDeDominio",
    "EstadoPedido",
    "EstrategiaDesconto",
    "Ingrediente",
    "ItemPedido",
    "ItemReceita",
    "Novo",
    "Pedido",
    "Produto",
    "ProdutoFactory",
    "Pronto",
    "Receita",
    "SemDesconto",
]
