"""Ingrediente: insumo com custo e estoque.

O encapsulamento esta aqui. O estoque e um atributo privado (`_estoque`)
exposto por uma property somente leitura. Para o estoque mudar, alguem
precisa chamar `baixar()` ou `repor()`, e esses metodos validam antes de
alterar.

Se `estoque` fosse um atributo publico, qualquer parte do sistema poderia
escrever `farinha.estoque = -500` e o objeto ficaria num estado que nao
existe no mundo real. Encapsular nao e esconder por esconder: e garantir
que o objeto nunca fique invalido.
"""

from __future__ import annotations

from decimal import Decimal

from doceria.erros import EstoqueInsuficiente, QuantidadeInvalida


class Ingrediente:
    """Insumo de uma receita: nome, unidade de medida, custo e estoque.

    O custo e sempre por uma unidade da medida escolhida. Se a unidade e
    "g", o custo e por grama. Quem compra pensa em embalagem, e para isso
    existe o construtor nomeado `comprado_em_embalagem()`.
    """

    def __init__(
        self,
        nome: str,
        unidade: str,
        custo_por_unidade: Decimal | float | str,
        estoque: Decimal | float | str = 0,
    ) -> None:
        self.nome = nome
        self.unidade = unidade
        self.custo_por_unidade = Decimal(str(custo_por_unidade))
        self._estoque = Decimal(str(estoque))

    @classmethod
    def comprado_em_embalagem(
        cls,
        nome: str,
        unidade: str,
        preco_pago: Decimal | float | str,
        tamanho_embalagem: Decimal | float | str,
    ) -> Ingrediente:
        """Cria o ingrediente a partir de como ele foi realmente comprado.

        Exemplo: R$ 20,00 no pacote de 5000 g de farinha. O custo por
        grama (R$ 0,004) e calculado aqui, uma vez, em vez de ficar a
        cargo de quem cadastra.
        """
        tamanho = Decimal(str(tamanho_embalagem))
        if tamanho <= 0:
            raise QuantidadeInvalida(f"A embalagem de {nome} precisa ser maior que zero")
        return cls(
            nome=nome,
            unidade=unidade,
            custo_por_unidade=Decimal(str(preco_pago)) / tamanho,
            estoque=tamanho,
        )

    @property
    def estoque(self) -> Decimal:
        """Somente leitura. Use baixar() ou repor() para alterar."""
        return self._estoque

    def baixar(self, quantidade: Decimal | float | str) -> Decimal:
        """Consome do estoque. Recusa se nao houver saldo suficiente.

        Estoque negativo de farinha nao existe: significa erro de
        lancamento. Por isso a operacao falha em vez de deixar passar.
        """
        quantidade = self._validar(quantidade)
        if quantidade > self._estoque:
            raise EstoqueInsuficiente(
                f"{self.nome}: pedido de {quantidade:g} {self.unidade} "
                f"com estoque de apenas {self._estoque:g} {self.unidade}"
            )
        self._estoque -= quantidade
        return self._estoque

    def repor(self, quantidade: Decimal | float | str) -> Decimal:
        """Devolve ao estoque: compra nova ou estorno de pedido cancelado."""
        self._estoque += self._validar(quantidade)
        return self._estoque

    def custo_de(self, quantidade: Decimal | float | str) -> Decimal:
        """Quanto custa consumir essa quantidade deste ingrediente."""
        return Decimal(str(quantidade)) * self.custo_por_unidade

    @staticmethod
    def _validar(quantidade: Decimal | float | str) -> Decimal:
        quantidade = Decimal(str(quantidade))
        if quantidade <= 0:
            raise QuantidadeInvalida(f"A quantidade precisa ser positiva (recebi {quantidade:g})")
        return quantidade

    def __str__(self) -> str:
        return (
            f"{self.nome:<22} {self._estoque:>9,.2f} {self.unidade:<3} "
            f"R$ {self.custo_por_unidade:.6f}/{self.unidade}"
        )
