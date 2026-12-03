"""Estrategias de desconto.  [padrao STRATEGY]

Uma confeitaria da desconto de mais de uma forma, e as regras nao se
parecem entre si:

    cupom de R$ 5,00         -> valor fixo, nao depende de nada
    10% na encomenda         -> proporcional ao subtotal
    15% a partir de 12 unid. -> depende da QUANTIDADE, nao do valor

Se tudo isso virasse um metodo `calcular_desconto(tipo, ...)` dentro de
Pedido, a classe Pedido passaria a ter um motivo de mudar que nao e dela:
toda promocao nova exigiria editar Pedido, e a classe que controla o
ciclo de vida da encomenda ficaria cheia de regra de promocao.

Strategy transforma o algoritmo em objeto. O Pedido guarda uma estrategia
e pergunta quanto descontar. Qual regra foi usada nao e assunto dele:

    pedido.aplicar_estrategia(DescontoPorQuantidade(12, "0.15"))
    pedido.desconto()   # o Pedido so pergunta

Todas recebem os mesmos dois parametros, subtotal e quantidade total, e
cada uma usa o que precisa. Esse contrato unico e o que permite trocar
uma pela outra sem o Pedido perceber.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from decimal import ROUND_HALF_UP, Decimal

from doceria.erros import DescontoInvalido

CENTAVOS = Decimal("0.01")


class EstrategiaDesconto(ABC):
    """Uma regra de desconto."""

    nome: str = "desconto"

    @abstractmethod 
    def calcular(self, subtotal: Decimal, quantidade_total: Decimal) -> Decimal:
        """Quantos reais descontar. Nunca mais que o subtotal."""

    @staticmethod
    def _arredondar(valor: Decimal) -> Decimal:
        return valor.quantize(CENTAVOS, rounding=ROUND_HALF_UP)

    @staticmethod
    def _validar_percentual(percentual: Decimal | float | str) -> Decimal:
        valor = Decimal(str(percentual))
        if not (0 <= valor <= 1):
            raise DescontoInvalido(
                f"O percentual precisa estar entre 0 e 1 (recebi {valor}). "
                "Para 15%, use 0.15."
            )
        return valor

    def __str__(self) -> str:
        return self.nome


class SemDesconto(EstrategiaDesconto):
    """Estrategia padrao do pedido.

    Existir uma estrategia "nenhum desconto" evita que o Pedido precise
    checar `if self._estrategia is None` antes de usar. O caso de ausencia
    passa a ser tratado por um objeto como qualquer outro, em vez de por
    um if espalhado pelo codigo.
    """

    nome = "sem desconto"

    def calcular(self, subtotal: Decimal, quantidade_total: Decimal) -> Decimal:
        return Decimal(0)


class DescontoPercentual(EstrategiaDesconto):
    """Percentual sobre o subtotal, sem condicao."""

    def __init__(self, percentual: Decimal | float | str) -> None:
        self.percentual = self._validar_percentual(percentual)
        self.nome = f"{self.percentual:.0%} sobre o total"

    def calcular(self, subtotal: Decimal, quantidade_total: Decimal) -> Decimal:
        return self._arredondar(subtotal * self.percentual)


class DescontoPorQuantidade(EstrategiaDesconto):
    """Desconto de atacado: so vale a partir de um minimo de unidades.

    E a regra real da duzia. Encomenda de 6 cookies paga preco cheio;
    de 12 em diante ganha desconto.
    """

    def __init__(self, minimo: int, percentual: Decimal | float | str) -> None:
        if minimo <= 0:
            raise DescontoInvalido(f"O minimo precisa ser positivo (recebi {minimo})")
        self.minimo = Decimal(str(minimo))
        self.percentual = self._validar_percentual(percentual)
        self.nome = f"{self.percentual:.0%} a partir de {minimo} unidades"

    def calcular(self, subtotal: Decimal, quantidade_total: Decimal) -> Decimal:
        if quantidade_total < self.minimo:
            return Decimal(0)
        return self._arredondar(subtotal * self.percentual)


class CupomValorFixo(EstrategiaDesconto):
    """Cupom de valor fixo, limitado ao subtotal.

    Esta estrategia ignora a quantidade por completo, e isso e
    proposital: mostra que o contrato da abstracao e "me diga quanto
    descontar", nao "faca uma conta com os dois parametros". Uma
    estrategia que usa so um deles continua valida, e o Pedido nao
    percebe diferenca.

    O limite existe porque um cupom de R$ 20,00 numa encomenda de
    R$ 12,00 nao pode gerar troco.
    """

    def __init__(self, valor: Decimal | float | str) -> None:
        self.valor = Decimal(str(valor))
        if self.valor <= 0:
            raise DescontoInvalido(f"O cupom precisa valer mais que zero (recebi {self.valor})")
        self.nome = f"cupom de R$ {self.valor:.2f}"

    def calcular(self, subtotal: Decimal, quantidade_total: Decimal) -> Decimal:
        return self._arredondar(min(self.valor, subtotal))
