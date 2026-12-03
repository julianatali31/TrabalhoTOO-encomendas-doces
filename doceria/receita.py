"""Receita: ficha tecnica que sabe o proprio custo.

Esta classe e o exemplo de abstracao do projeto. Quem precisa saber
quanto custa um cookie chama:

    receita.custo_por_unidade()

E recebe um numero. Nao precisa saber que por tras disso existe uma soma
sobre uma lista de itens, uma multiplicacao por ingrediente e uma divisao
pelo rendimento. A complexidade existe, mas fica do lado de dentro.
"""

from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal

from doceria.erros import (
    EstoqueInsuficiente,
    QuantidadeInvalida,
    UnidadeIncompativel,
)
from doceria.ingrediente import Ingrediente


@dataclass(frozen=True)
class ItemReceita:
    """Um ingrediente e quanto dele a receita usa.

    frozen=True: depois de criado, nao muda. Alterar a composicao de uma
    receita significa trocar o item, nao editar o que ja esta la.
    """

    ingrediente: Ingrediente
    quantidade: Decimal

    def custo(self) -> Decimal:
        return self.ingrediente.custo_de(self.quantidade)


class Receita:
    """Lista de ingredientes com quantidades e um rendimento."""

    def __init__(self, nome: str, rendimento: int) -> None:
        if rendimento <= 0:
            raise QuantidadeInvalida(
                f"A receita '{nome}' precisa render mais que zero para ter custo por unidade"
            )
        self.nome = nome
        self.rendimento = Decimal(str(rendimento))
        self._itens: list[ItemReceita] = []

    @property
    def itens(self) -> tuple[ItemReceita, ...]:
        """Tupla, nao lista: o chamador nao insere nem remove itens por fora."""
        return tuple(self._itens)

    def adicionar(
        self, ingrediente: Ingrediente, quantidade: Decimal | float | str, unidade: str
    ) -> Receita:
        """Acrescenta um ingrediente. Devolve self para permitir encadear.

        A unidade informada precisa ser a mesma do ingrediente cadastrado.
        Sem essa checagem, escrever 2 quando o ingrediente esta em gramas
        (querendo dizer 2 kg) daria um custo mil vezes menor, e o erro nao
        apareceria em lugar nenhum: a margem sairia otima e a decisao de
        preco seria tomada em cima de um numero errado.
        """
        if unidade != ingrediente.unidade:
            raise UnidadeIncompativel(
                f"{ingrediente.nome} e medido em '{ingrediente.unidade}', "
                f"mas a receita informou '{unidade}'"
            )
        quantidade = Decimal(str(quantidade))
        if quantidade <= 0:
            raise QuantidadeInvalida(
                f"A quantidade de {ingrediente.nome} precisa ser positiva"
            )
        self._itens.append(ItemReceita(ingrediente, quantidade))
        return self

    def custo_total(self) -> Decimal:
        """Custo de uma receita inteira."""
        return sum((item.custo() for item in self._itens), Decimal(0))

    def custo_por_unidade(self) -> Decimal:
        """Custo de uma unidade produzida."""
        return self.custo_total() / self.rendimento

    def composicao(self) -> list[tuple[str, Decimal, Decimal]]:
        """Ficha tecnica ordenada pelo peso de cada ingrediente no custo.

        Devolve (nome, custo, percentual). E o relatorio que mostra que
        trocar o chocolate muda mais o custo do que economizar na farinha.
        """
        total = self.custo_total()
        linhas = [
            (
                item.ingrediente.nome,
                item.custo(),
                (item.custo() / total * 100) if total else Decimal(0),
            )
            for item in self._itens
        ]
        return sorted(linhas, key=lambda linha: linha[1], reverse=True)

    def consumir(self, lotes: Decimal | float | str) -> None:
        """Baixa do estoque os insumos de `lotes` receitas.

        lotes = 1 consome a receita inteira, 0.5 consome metade.

        Valida tudo antes de alterar qualquer coisa. Se o terceiro
        ingrediente nao tiver saldo, nenhum dos tres e baixado: o estoque
        nao fica meio consumido. E a mesma ideia de uma transacao de banco
        de dados, feita a mao.
        """
        fator = Decimal(str(lotes))
        necessario = [(item.ingrediente, item.quantidade * fator) for item in self._itens]

        for ingrediente, quantidade in necessario:
            if quantidade > ingrediente.estoque:
                raise EstoqueInsuficiente(
                    f"{ingrediente.nome}: faltam "
                    f"{quantidade - ingrediente.estoque:g} {ingrediente.unidade} "
                    f"para produzir {fator:g}x {self.nome}"
                )

        for ingrediente, quantidade in necessario:
            ingrediente.baixar(quantidade)

    def devolver(self, lotes: Decimal | float | str) -> None:
        """Estorna ao estoque. Usado no cancelamento de pedido."""
        fator = Decimal(str(lotes))
        for item in self._itens:
            item.ingrediente.repor(item.quantidade * fator)

    def __str__(self) -> str:
        return (
            f"{self.nome} (rende {self.rendimento:g}) "
            f"custo R$ {self.custo_total():.2f} | R$ {self.custo_por_unidade():.2f}/un"
        )
