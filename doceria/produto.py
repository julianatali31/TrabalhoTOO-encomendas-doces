"""Produto, suas duas formas concretas e a fabrica que as cria.

Aqui estao a heranca, o polimorfismo e o padrao Factory.

Uma confeitaria vende duas coisas diferentes: o que ela mesma produz e o
que ela compra pronto para revender. As duas tem nome, preco e margem,
mas o custo de cada uma vem de um lugar completamente diferente:

    doce de receita -> custo da receita dividido pelo rendimento
    revenda         -> preco que eu paguei no fornecedor

Uma classe unica com um campo opcional `receita` obrigaria a escrever
`if self.receita is not None` em todo lugar que precisasse do custo, e
alguem teria que escolher o que fazer quando a receita fosse nula. Esse
"o que fazer" vira o bug. A classe abstrata resolve antes: declarar
`custo_unitario()` como @abstractmethod obriga toda subclasse a dizer de
onde vem o custo dela, e Python se recusa a instanciar quem nao disser.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from decimal import ROUND_HALF_UP, Decimal
from typing import ClassVar

from doceria.erros import (
    DadosDoProdutoIncompletos,
    TipoDeProdutoDesconhecido,
)
from doceria.receita import Receita

CENTAVOS = Decimal("0.01")


class Produto(ABC):
    """Qualquer item do catalogo: tem nome, preco de venda e margem.

    As contas de margem sao escritas UMA vez, aqui, e herdadas por todas
    as subclasses. As subclasses nao reescrevem nenhuma delas: elas so
    informam o custo, e as contas herdadas passam a funcionar.
    """

    def __init__(self, nome: str, preco_venda: Decimal | float | str) -> None:
        self.nome = nome
        self.preco_venda = Decimal(str(preco_venda))

    @abstractmethod
    def custo_unitario(self) -> Decimal:
        """De onde vem o custo de uma unidade deste produto."""

    @abstractmethod
    def reservar_insumos(self, unidades: Decimal) -> None:
        """Consome do estoque o necessario para produzir `unidades`."""

    @abstractmethod
    def devolver_insumos(self, unidades: Decimal) -> None:
        """Estorna ao estoque. Usado no cancelamento do pedido."""

    def margem_valor(self) -> Decimal:
        """Quantos reais sobram em cada unidade vendida."""
        return self.preco_venda - self.custo_unitario()

    def margem_percentual(self) -> Decimal:
        """Quanto por cento do preco de venda e lucro."""
        if self.preco_venda <= 0:
            return Decimal(0)
        bruta = self.margem_valor() / self.preco_venda * 100
        return bruta.quantize(CENTAVOS, rounding=ROUND_HALF_UP)

    def no_prejuizo(self) -> bool:
        return self.margem_valor() < 0

    def __str__(self) -> str:
        aviso = "  PREJUIZO" if self.no_prejuizo() else ""
        return (
            f"{self.nome:<24} venda R$ {self.preco_venda:>7.2f} | "
            f"custo R$ {self.custo_unitario():>6.2f} | "
            f"margem {self.margem_percentual():>6.2f}%{aviso}"
        )


class DoceDeReceita(Produto):
    """Doce que a confeitaria produz. O custo vem da ficha tecnica."""

    def __init__(self, nome: str, preco_venda, receita: Receita) -> None:
        super().__init__(nome, preco_venda)
        self.receita = receita

    def custo_unitario(self) -> Decimal:
        """Calculado na hora, nunca copiado.

        Se o preco da manteiga subir, a proxima consulta ja reflete o novo
        custo. Nao existe um campo guardado para ficar desatualizado.
        """
        return self.receita.custo_por_unidade()

    def _lotes(self, unidades: Decimal) -> Decimal:
        """Quantas receitas inteiras equivalem a `unidades` deste doce.

        Vender 6 cookies de uma receita que rende 15 consome 0,4 da receita.
        """
        return Decimal(str(unidades)) / self.receita.rendimento

    def reservar_insumos(self, unidades: Decimal) -> None:
        self.receita.consumir(self._lotes(unidades))

    def devolver_insumos(self, unidades: Decimal) -> None:
        self.receita.devolver(self._lotes(unidades))


class DoceRevenda(Produto):
    """Item comprado pronto e revendido: refrigerante, cafe, bala.

    Nao tem receita e nao movimenta estoque de ingredientes, por isso os
    dois metodos de insumo nao fazem nada. Essa e a resposta honesta: nao
    e que a operacao falhou, e que nao existe insumo para movimentar.
    """

    def __init__(self, nome: str, preco_venda, custo_compra) -> None:
        super().__init__(nome, preco_venda)
        self.custo_compra = Decimal(str(custo_compra))

    def custo_unitario(self) -> Decimal:
        return self.custo_compra

    def reservar_insumos(self, unidades: Decimal) -> None:
        return None

    def devolver_insumos(self, unidades: Decimal) -> None:
        return None


class ProdutoFactory:
    """Cria o produto certo a partir do tipo pedido.  [padrao FACTORY]

    Sem a fabrica, quem cadastra produto precisaria conhecer as classes
    concretas e escolher a certa:

        if tipo == "receita":
            produto = DoceDeReceita(nome, preco, receita)
        elif tipo == "revenda":
            produto = DoceRevenda(nome, preco, custo)

    Esse if apareceria em todo lugar que cria produto: no cadastro, na
    importacao de planilha, nos testes. Um tipo novo exigiria achar e
    editar todos eles.

    A fabrica concentra essa decisao em um lugar. Quem chama passa o tipo
    como texto e recebe um Produto pronto, sem conhecer as subclasses.
    """

    _tipos: ClassVar[dict[str, type[Produto]]] = {
        "receita": DoceDeReceita,
        "revenda": DoceRevenda,
    }

    # Qual informacao extra cada tipo exige, alem de nome e preco.
    _obrigatorios: ClassVar[dict[str, str]] = {
        "receita": "receita",
        "revenda": "custo_compra",
    }

    @classmethod
    def criar(cls, tipo: str, nome: str, preco_venda, **extras) -> Produto:
        chave = str(tipo).strip().lower()
        classe = cls._tipos.get(chave)
        if classe is None:
            raise TipoDeProdutoDesconhecido(
                f"Tipo '{tipo}' nao existe. Disponiveis: {', '.join(cls.tipos_disponiveis())}"
            )

        exigido = cls._obrigatorios.get(chave)
        if exigido and exigido not in extras:
            raise DadosDoProdutoIncompletos(
                f"Produto do tipo '{chave}' precisa de '{exigido}' para saber o custo dele"
            )
        return classe(nome, preco_venda, **extras)

    @classmethod
    def registrar_tipo(cls, chave: str, classe: type[Produto], campo_obrigatorio: str = "") -> None:
        """Permite um tipo novo sem alterar nenhuma classe existente.

        E o Principio Aberto-Fechado: aberto para extensao, fechado para
        modificacao. Um tipo novo e uma classe nova mais uma chamada
        aqui, e nem Produto nem a fabrica precisam ser editados.
        """
        if not issubclass(classe, Produto):
            raise TipoDeProdutoDesconhecido(f"{classe.__name__} nao e um Produto")
        cls._tipos[chave.strip().lower()] = classe
        if campo_obrigatorio:
            cls._obrigatorios[chave.strip().lower()] = campo_obrigatorio

    @classmethod
    def tipos_disponiveis(cls) -> list[str]:
        return sorted(cls._tipos)
