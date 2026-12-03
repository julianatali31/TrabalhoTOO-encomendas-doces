"""PADRAO STRATEGY: estrategias de desconto."""

from decimal import Decimal

import pytest

from doceria import (
    CupomValorFixo,
    DescontoPercentual,
    DescontoPorQuantidade,
    DoceDeReceita,
    EstrategiaDesconto,
    Pedido,
    SemDesconto,
)
from doceria.erros import DescontoInvalido


class TestSemDesconto:
    def test_nao_desconta_nada(self):
        assert SemDesconto().calcular(Decimal(100), Decimal(20)) == Decimal(0)

    def test_e_a_estrategia_padrao_do_pedido(self):
        """Ter um objeto para o caso "nenhum desconto" evita o
        if self._estrategia is None espalhado pelo Pedido."""
        assert isinstance(Pedido(1, "Bia").estrategia_desconto, SemDesconto)


class TestDescontoPercentual:
    def test_dez_por_cento(self):
        assert DescontoPercentual("0.10").calcular(Decimal(100), Decimal(1)) == Decimal("10.00")

    def test_nao_depende_da_quantidade(self):
        estrategia = DescontoPercentual("0.10")
        assert estrategia.calcular(Decimal(100), Decimal(1)) == estrategia.calcular(
            Decimal(100), Decimal(999)
        )

    def test_arredonda_a_centavo(self):
        assert DescontoPercentual("0.15").calcular(Decimal("33.33"), Decimal(1)) == Decimal("5.00")

    def test_percentual_acima_de_um_e_recusado(self):
        """15% se escreve 0.15, nao 15."""
        with pytest.raises(DescontoInvalido):
            DescontoPercentual(15)

    def test_percentual_negativo_e_recusado(self):
        with pytest.raises(DescontoInvalido):
            DescontoPercentual("-0.1")


class TestDescontoPorQuantidade:
    def test_abaixo_do_minimo_nao_desconta(self):
        """Encomenda de 6 cookies paga preco cheio."""
        estrategia = DescontoPorQuantidade(12, "0.15")
        assert estrategia.calcular(Decimal(100), Decimal(6)) == Decimal(0)

    def test_exatamente_no_minimo_ja_desconta(self):
        estrategia = DescontoPorQuantidade(12, "0.15")
        assert estrategia.calcular(Decimal(100), Decimal(12)) == Decimal("15.00")

    def test_acima_do_minimo_desconta(self):
        estrategia = DescontoPorQuantidade(12, "0.15")
        assert estrategia.calcular(Decimal(100), Decimal(24)) == Decimal("15.00")

    def test_minimo_zero_e_recusado(self):
        with pytest.raises(DescontoInvalido):
            DescontoPorQuantidade(0, "0.15")


class TestCupomValorFixo:
    def test_desconta_o_valor_do_cupom(self):
        assert CupomValorFixo("5.00").calcular(Decimal(100), Decimal(1)) == Decimal("5.00")

    def test_nunca_passa_do_subtotal(self):
        """Cupom de R$ 20 numa encomenda de R$ 12 nao gera troco."""
        assert CupomValorFixo("20.00").calcular(Decimal(12), Decimal(1)) == Decimal("12.00")

    def test_ignora_a_quantidade_e_continua_valido(self):
        """O contrato e "me diga quanto descontar", nao "use os dois
        parametros". Uma estrategia que usa so um continua valida."""
        estrategia = CupomValorFixo("5.00")
        assert estrategia.calcular(Decimal(100), Decimal(1)) == estrategia.calcular(
            Decimal(100), Decimal(50)
        )

    def test_cupom_zerado_e_recusado(self):
        with pytest.raises(DescontoInvalido):
            CupomValorFixo(0)


class TestIntercambiabilidade:
    """O ponto do padrao: trocar a regra sem tocar em Pedido."""

    @pytest.mark.parametrize(
        "estrategia",
        [
            SemDesconto(),
            DescontoPercentual("0.10"),
            DescontoPorQuantidade(12, "0.15"),
            CupomValorFixo("5.00"),
        ],
    )
    def test_pedido_aceita_qualquer_estrategia(
        self, cookie: DoceDeReceita, estrategia: EstrategiaDesconto
    ):
        pedido = Pedido(1, "Bia")
        pedido.adicionar_item(cookie, 12)
        pedido.aplicar_estrategia(estrategia)
        assert pedido.desconto() >= 0
        assert pedido.total() <= pedido.subtotal()

    def test_a_mesma_encomenda_muda_de_total_so_trocando_a_estrategia(
        self, cookie: DoceDeReceita
    ):
        pedido = Pedido(1, "Bia")
        pedido.adicionar_item(cookie, 12)  # subtotal 48,00

        pedido.aplicar_estrategia(SemDesconto())
        assert pedido.total() == Decimal("48.00")

        pedido.aplicar_estrategia(DescontoPorQuantidade(12, "0.15"))
        assert pedido.total() == Decimal("40.80")

        pedido.aplicar_estrategia(CupomValorFixo("5.00"))
        assert pedido.total() == Decimal("43.00")

    def test_estrategia_nova_funciona_sem_alterar_pedido(self, cookie: DoceDeReceita):
        class FreteGratisAcimaDe50(EstrategiaDesconto):
            nome = "frete gratis acima de R$ 50"

            def calcular(self, subtotal: Decimal, quantidade_total: Decimal) -> Decimal:
                return Decimal("8.00") if subtotal >= 50 else Decimal(0)

        pedido = Pedido(1, "Bia")
        pedido.adicionar_item(cookie, 20)  # subtotal 80,00
        pedido.aplicar_estrategia(FreteGratisAcimaDe50())
        assert pedido.total() == Decimal("72.00")

    def test_estrategia_abstrata_nao_pode_ser_instanciada(self):
        with pytest.raises(TypeError):
            EstrategiaDesconto()  # type: ignore[abstract]
